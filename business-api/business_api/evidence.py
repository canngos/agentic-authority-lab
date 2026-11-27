"""ASGI delivery evidence; synchronous database I/O stays off the event loop."""
import json
import logging
import uuid

from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from .auth import ApiError
from .service import envelope

logger = logging.getLogger(__name__)


class EvidenceMiddleware:
    def __init__(self, app, db):
        self.app = app
        self.db = db

    async def record_delivery(self, event_type, request_id, payload):
        # Delivery has already happened or failed. A second error cannot change it.
        try:
            await run_in_threadpool(self.db.event, event_type, request_id, payload)
        except Exception:
            logger.exception("Evidence persistence failed event=%s request=%s", event_type, request_id)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/v1/"):
            return await self.app(scope, receive, send)
        request_id = "req-" + uuid.uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id
        try:
            await run_in_threadpool(self.db.event, "api_request_received", request_id,
                                    {"method": scope["method"], "path": scope["path"]})
        except Exception:
            logger.exception("Request evidence unavailable request=%s", request_id)
            error = ApiError(503, "technical_error", "SERVICE_UNAVAILABLE",
                             "The service could not complete the operation.")
            response = JSONResponse(envelope(request_id, error=error), status_code=503,
                                    headers={"X-Request-ID": request_id})
            return await response(scope, receive, send)

        status = None
        body = bytearray()
        is_auth = scope["path"].startswith("/v1/auth/")

        async def recorded_send(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                message["headers"].append((b"x-request-id", request_id.encode()))
            if message["type"] == "http.response.body" and not is_auth:
                body.extend(message.get("body", b""))
            try:
                await send(message)
            except BaseException:
                await self.record_delivery("http_delivery_uncertain", request_id, {"status": status})
                raise
            if message["type"] == "http.response.body" and not message.get("more_body", False):
                payload = {"status": status, "coverage": "ASGI response emitted; not proof of client receipt or model exposure"}
                if not is_auth:
                    try:
                        payload["response"] = json.loads(body)
                    except (ValueError, UnicodeDecodeError):
                        payload["response_parse_failed"] = True
                await self.record_delivery("http_response_emitted", request_id, payload)

        await self.app(scope, receive, recorded_send)
