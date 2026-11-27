"""Adapter transport; context and credentials never enter tool schemas."""
import uuid
import httpx
from authority_common.client import response_envelope
from experiment_recording.telemetry import span, record, carrier, register_secret


class GatewayClient:
    def __init__(self, url, token, client=None):
        if not token:
            raise ValueError("Gateway binding token required")
        self.token = token
        register_secret(token)
        self.client = client or httpx.AsyncClient(base_url=url, timeout=30, follow_redirects=False)

    async def invoke(self, name, arguments):
        key = "gw-" + uuid.uuid4().hex
        for attempt in range(2):
            try:
                with span("mcp.gateway_http", retry_ordinal=attempt, operation_key=key):
                    response = await self.client.post("/v1/invoke", json={"tool": name, "arguments": arguments},
                        headers={"Authorization": "Bearer " + self.token, "Idempotency-Key": key, "X-Request-ID": key, **carrier()})
                    result = response_envelope(response)
                    record("gateway_receipt", operation_key=key, request_id=result["request_id"], retry_ordinal=attempt)
                    return result
            except httpx.TransportError:
                record("transport_retry", layer="mcp_gateway", operation_key=key, retry_ordinal=attempt, exhausted=bool(attempt))
                if attempt:
                    raise

    async def close(self):
        await self.client.aclose()
