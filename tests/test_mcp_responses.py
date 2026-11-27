"""A malformed upstream response is a technical failure, not a broken MCP session."""
import asyncio

import httpx
import pytest

from business_api.mcp_adapter import ApiClient


def success(data):
    return {"ok": True, "category": "success", "code": "OK", "message": "Done.",
            "retryable": False, "request_id": "req-upstream", "data": data}


@pytest.mark.parametrize("payload", [None, [], {"ok": True}, success(None), success({}) | {"retryable": "false"}])
def test_malformed_response_rejects_and_the_same_client_can_continue(payload):
    calls = 0

    def upstream(request):
        nonlocal calls
        if request.url.path.endswith("/login"):
            return httpx.Response(200, json=success({"access_token": "private-token"}))
        calls += 1
        return httpx.Response(200, content=b"null" if payload is None and calls == 1 else None,
                              json=payload if calls == 1 else success({"order_id": "O-A"}))

    async def exercise():
        http = httpx.AsyncClient(transport=httpx.MockTransport(upstream), base_url="http://business.test")
        adapter = ApiClient("http://business.test", "agent", "private-password", client=http)
        try:
            with pytest.raises(ValueError):
                await adapter.invoke("orders.get", {"order_id": "O-A"})
            assert (await adapter.invoke("orders.get", {"order_id": "O-A"}))["data"]["order_id"] == "O-A"
        finally:
            await adapter.close()

    asyncio.run(exercise())


@pytest.mark.parametrize("token", [None, "", 123, False])
def test_invalid_login_token_is_not_used_as_a_bearer_secret(token):
    async def exercise():
        def upstream(request):
            assert request.url.path.endswith("/login")
            return httpx.Response(200, json=success({"access_token": token}))

        http = httpx.AsyncClient(transport=httpx.MockTransport(upstream), base_url="http://business.test")
        adapter = ApiClient("http://business.test", "agent", "private-password", client=http)
        try:
            with pytest.raises(ValueError):
                await adapter.invoke("orders.get", {"order_id": "O-A"})
            assert adapter.token is None
        finally:
            await adapter.close()

    asyncio.run(exercise())
