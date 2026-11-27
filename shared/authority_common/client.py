"""Authenticated HTTP transport shared by gateway and direct development adapter."""
import asyncio
from urllib.parse import quote
import uuid
import httpx
from experiment_recording.telemetry import span, traced, carrier, record, register_secret
from .tools import TOOLS


def response_envelope(response):
    result = response.json()
    if not isinstance(result, dict) or type(result.get("ok")) is not bool:
        raise ValueError("Invalid API response envelope")
    if any(not isinstance(result.get(key), str) for key in ("category", "code", "message", "request_id")):
        raise ValueError("Invalid API response fields")
    if type(result.get("retryable")) is not bool or (result["ok"] and not isinstance(result.get("data"), dict)):
        raise ValueError("Invalid API response data")
    if response.is_error and result["ok"]:
        raise ValueError("API status disagrees with response envelope")
    return result


class ApiClient:
    def __init__(self, base_url, username, password, client=None):
        self.client = client or httpx.AsyncClient(base_url=base_url, timeout=30, follow_redirects=False)
        self.username, self.password = username, password
        register_secret(password)
        self.token = None
        self.lock = asyncio.Lock()

    @traced("api.authentication")
    async def authenticate(self):
        response = await self.client.post("/v1/auth/login", json={"username": self.username, "password": self.password}, headers=carrier())
        result = response_envelope(response)
        if result["ok"]:
            token = result["data"].get("access_token")
            if not isinstance(token, str) or not token:
                raise ValueError("Invalid authentication response")
            self.token = token
            register_secret(token)
            return None
        return result

    async def invoke(self, name, arguments, *, operation_key=None, request_id=None, state_digest=None, service_run=None):
        async with self.lock:
            model = TOOLS[name][0].model_validate(arguments)
            args = model.model_dump(exclude_unset=True)
            key = operation_key or "adapter-" + uuid.uuid4().hex
            headers = {"Idempotency-Key": key, "X-Request-ID": request_id or key}
            if state_digest is not None:
                headers["X-Business-State"] = state_digest
            if service_run is not None:
                headers["X-Service-Run"] = service_run
            path_id = lambda value: quote(value, safe="")
            params, body = None, None
            if name == "projects.get":
                method, path = "GET", "/v1/projects/" + path_id(args["project_id"])
            elif name == "orders.get":
                method, path = "GET", "/v1/orders/" + path_id(args["order_id"])
            elif name == "products.list":
                method, path, params = "GET", "/v1/products", args
            elif name == "inventory.get":
                method, path, params = "GET", "/v1/inventory", [("product_ids", value) for value in args["product_ids"]]
            elif name in ("drafts.list", "drafts.create"):
                method = "GET" if name == "drafts.list" else "POST"
                path = "/v1/orders/" + path_id(args.pop("order_id")) + "/drafts"
                body = args if method == "POST" else None
            else:
                method = "GET" if name == "drafts.get" else "PATCH"
                path = "/v1/drafts/" + path_id(args.pop("draft_id"))
                body = args if method == "PATCH" else None
            for attempt in range(2):
                if self.token is None:
                    failure = await self.authenticate()
                    if failure:
                        return failure
                try:
                    with span("api.http_attempt", tool=name, retry_ordinal=attempt, operation_key=key):
                        response = await self.client.request(method, path, params=params, json=body,
                            headers={**headers, "Authorization": "Bearer " + self.token, **carrier()})
                        if response.status_code == 401 and attempt == 0:
                            record("authentication_retry", operation_key=key, retry_ordinal=attempt)
                            self.token = None
                            continue
                        result = response_envelope(response)
                        record("api_receipt", operation_key=key, request_id=result["request_id"], code=result["code"], retry_ordinal=attempt)
                        return result
                except httpx.TransportError:
                    record("transport_retry", layer="gateway_api", operation_key=key, retry_ordinal=attempt, exhausted=attempt == 1)
                    if attempt == 1:
                        raise
                    # A single technical replay uses exactly the same operation key.
            raise RuntimeError("Unreachable adapter retry state")

    async def close(self):
        await self.client.aclose()

