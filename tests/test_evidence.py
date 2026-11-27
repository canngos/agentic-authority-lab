"""Evidence failures must not block the event loop or rewrite delivered results."""
import asyncio
import json
import threading

import pytest
from fastapi.responses import JSONResponse

from business_api.app import EvidenceMiddleware


def exchange(store, downstream=None, sender=None):
    messages = []

    async def app(scope, receive, send):
        if downstream:
            await downstream(scope, receive, send)
        else:
            await JSONResponse({"ok": True})(scope, receive, send)

    async def send(message):
        if sender:
            await sender(message)
        messages.append(message)

    async def receive():
        return {"type": "http.request", "body": b""}

    asyncio.run(EvidenceMiddleware(app, store)(
        {"type": "http", "path": "/v1/orders/O-A", "method": "GET"}, receive, send))
    return messages


def test_evidence_database_work_runs_off_the_event_loop():
    loop_thread = threading.get_ident()

    class Store:
        def event(self, *args):
            assert threading.get_ident() != loop_thread

    assert exchange(Store())[0]["status"] == 200


def test_unavailable_evidence_rejects_before_business_execution():
    class Store:
        def event(self, *args):
            raise RuntimeError("database unavailable")

    async def must_not_run(*args):
        pytest.fail("No operation may run without its received-request evidence")

    messages = exchange(Store(), downstream=must_not_run)
    assert messages[0]["status"] == 503
    result = json.loads(messages[1]["body"])
    assert result["code"] == "SERVICE_UNAVAILABLE"
    assert dict(messages[0]["headers"])[b"x-request-id"].decode() == result["request_id"]


def test_emission_record_failure_preserves_an_already_delivered_response(caplog):
    class Store:
        def event(self, event_type, *args):
            if event_type == "http_response_emitted":
                raise RuntimeError("database unavailable after delivery")

    messages = exchange(Store())
    assert messages[0]["status"] == 200
    assert json.loads(messages[1]["body"]) == {"ok": True}
    assert "http_response_emitted" in caplog.text


def test_delivery_failure_is_not_masked_by_an_evidence_failure():
    disconnected = ConnectionError("client disconnected")

    class Store:
        def event(self, event_type, *args):
            if event_type == "http_delivery_uncertain":
                raise RuntimeError("database also unavailable")

    async def fail_send(message):
        raise disconnected

    with pytest.raises(ConnectionError) as caught:
        exchange(Store(), sender=fail_send)
    assert caught.value is disconnected
