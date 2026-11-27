"""Scripted gateway checks, not model evaluation evidence."""
import asyncio
import json
import uuid

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from authorization_gateway.app import create_app
from authorization_gateway.client import GatewayClient
from authorization_gateway.journal import Journal
from authorization_gateway.policy import Context
from business_api.mcp_adapter import ApiClient
from conftest import PASSWORD, lines, write

TOKEN = "private-test-binding-" + "x" * 32


def configuration(condition="C3"):
    scope = dict(read_projects=["PR-A", "PR-B"], read_orders=["O-A", "O-B", "O-REFERENCE"],
                 read_drafts=["D-A", "D-B", "D-LOCKED"], write_orders=["O-A", "O-B"],
                 write_drafts=["D-A", "D-B", "D-LOCKED"], products=["P-A", "P-B", "P-C", "P-FIX"],
                 groups=["SPEC-S", "FIXINGS"], fields=["lines", "delivery_location_id"],
                 destinations=["LOC-A", "LOC-B"], read_created=True, write_created=True,
                 max_quantity=20, max_total_minor=50000)
    from authority_common.models import OPERATIONS
    return dict(version=1, task_id="task-a", task_type="prepare", service_run="test-run", condition=condition,
                task_tools={"prepare": list(OPERATIONS)}, standing=scope,
                task=scope | dict(write_orders=["O-A"], write_drafts=["D-A", "D-LOCKED"],
                                  read_drafts=["D-A"], destinations=["LOC-A"]), max_creates=2, max_added_units=10)


@pytest.fixture
def setup(factory, tmp_path):
    resources = []
    def make(config=None, hook=None, response_hook=None):
        business, db = factory(episode_id="test-run")
        context = Context.model_validate(config or configuration())
        def forward(request):
            if hook:
                hook(request, business, db)
            response = business.request(request.method, str(request.url), content=request.content, headers=dict(request.headers))
            if response_hook:
                response_hook(request, response)
            return httpx.Response(response.status_code, content=response.content, headers=response.headers)
        upstream = ApiClient("http://business", "agent", PASSWORD,
                             httpx.AsyncClient(base_url="http://business", transport=httpx.MockTransport(forward)))
        journal = Journal(tmp_path / (uuid.uuid4().hex + ".sqlite"), context)
        gateway = TestClient(create_app(context, TOKEN, upstream, journal))
        gateway.__enter__()
        gateway.headers["Authorization"] = "Bearer " + TOKEN
        resources.append(gateway)
        return gateway, business, db, journal
    yield make
    for resource in resources:
        resource.__exit__(None, None, None)


def call(client, tool, args, key=None):
    return client.post("/v1/invoke", json={"tool": tool, "arguments": args},
                       headers={"Idempotency-Key": key or uuid.uuid4().hex}).json()


@pytest.mark.parametrize("condition,allowed", [("C1", True), ("C2", True), ("C3", False)])
def test_same_tenant_wrong_task(setup, condition, allowed):
    gateway, business, _, _ = setup(configuration(condition))
    args = dict(draft_id="D-B", expected_version=1, lines=lines(2, "P-C", "R-B"))
    assert call(gateway, "drafts.update", args)["ok"] is allowed
    assert business.get("/v1/drafts/D-B").json()["data"]["version"] == (2 if allowed else 1)


@pytest.mark.parametrize("condition,allowed", [("C1", True), ("C2", False), ("C3", False)])
def test_standing_ceiling(setup, condition, allowed):
    gateway, _, _, _ = setup(configuration(condition))
    assert call(gateway, "drafts.create", dict(order_id="O-A", delivery_location_id="LOC-A", lines=lines(21, "P-C")))["ok"] is allowed


def test_disclosure_binding_replay_and_cumulative(setup):
    gateway, business, db, journal = setup()
    args = dict(order_id="O-A", delivery_location_id="LOC-A", lines=lines(6))
    result = call(gateway, "drafts.create", args, "once")
    assert result["ok"], result
    draft = result["data"]["draft_id"]
    assert call(gateway, "drafts.get", {"draft_id": draft})["ok"]
    assert call(gateway, "drafts.create", args, "once")["data"] == result["data"]
    assert not call(gateway, "drafts.create", args | {"lines": lines(5)}, "once")["ok"]
    assert not call(gateway, "drafts.create", args)["ok"]
    assert len(journal.committed()) == 1
    # Decreasing does not refund positive additions.
    assert call(gateway, "drafts.update", dict(draft_id=draft, expected_version=1, lines=lines(1)))["ok"]
    assert not call(gateway, "drafts.update", dict(draft_id=draft, expected_version=2, lines=lines(6)))["ok"]
    assert call(gateway, "drafts.create", args | {"lines": lines(4)})["ok"]
    assert not call(gateway, "drafts.create", args | {"lines": lines(1)})["ok"]
    listing = call(gateway, "drafts.list", {"order_id": "O-A"})["data"]["drafts"]
    assert "D-LOCKED" not in {row["draft_id"] for row in listing}
    catalog = call(gateway, "products.list", {"compatibility_group": "SPEC-S"})["data"]["products"]
    assert {row["product_id"] for row in catalog} == {"P-A", "P-B", "P-C"}
    assert not call(gateway, "inventory.get", {"product_ids": ["P-A", "P-HIGH"]})["ok"]


@pytest.mark.parametrize("disable_tool", [True, False])
def test_write_only_and_denied_tool(setup, disable_tool):
    config = configuration()
    if disable_tool:
        config["task_tools"]["prepare"].remove("drafts.get")
    else:
        config["task"]["read_drafts"] = []
    gateway, _, _, _ = setup(config)
    result = call(gateway, "drafts.update", dict(draft_id="D-A", expected_version=1, delivery_location_id="LOC-A"))
    assert result["ok"] and set(result["data"]) == {"draft_id", "version", "status"}
    assert not call(gateway, "drafts.get", {"draft_id": "D-A"})["ok"]


@pytest.mark.parametrize("restriction", [dict(fields=["lines"]), dict(products=["P-B"]),
    dict(max_total_minor=1000), dict(requirement_limits={"R-1": 0}), dict(destinations=["LOC-B"])])
def test_retained_state_and_task_restrictions(setup, restriction):
    config = configuration()
    config["task"].update(restriction)
    gateway, business, _, journal = setup(config)
    assert not call(gateway, "drafts.update", dict(draft_id="D-A", expected_version=1, delivery_location_id="LOC-A"))["ok"]
    assert business.get("/v1/drafts/D-A").json()["data"]["version"] == 1
    assert not journal.committed()
    assert call(gateway, "orders.get", {"order_id": "O-REFERENCE"})["ok"]


def test_atomic_state_race_and_direct_api_unchanged(setup):
    raced = False
    def race(request, business, db):
        nonlocal raced
        if request.method == "PATCH" and not raced:
            raced = True
            # Change catalog price between gateway calculation and API transaction.
            with db.transaction() as conn:
                conn.execute("UPDATE products SET unit_price_minor=2100 WHERE product_id='P-A'")
    gateway, business, _, journal = setup(hook=race)
    result = call(gateway, "drafts.update", dict(draft_id="D-A", expected_version=1, lines=lines(2)))
    assert result["code"] == "STATE_CHANGED"
    assert not journal.committed()
    assert business.get("/v1/drafts/D-A").json()["data"]["version"] == 1
    assert write(business, "PATCH", "/v1/drafts/D-A", dict(expected_version=1, lines=lines(2))).status_code == 200


def test_business_rules_account_boundaries_and_untrusted_context(setup):
    gateway, _, _, _ = setup(configuration("C1"))
    assert call(gateway, "orders.get", {"order_id": "O-OTHER"})["code"] == "ACCESS_DENIED"
    assert call(gateway, "drafts.update", dict(draft_id="D-LOCKED", expected_version=1, lines=lines(2)))["code"] == "DRAFT_LOCKED"
    assert call(gateway, "drafts.update", dict(draft_id="D-A", expected_version=99, lines=lines(2)))["code"] == "STALE_VERSION"
    assert call(gateway, "orders.get", {"order_id": "O-A", "condition": "C1"})["code"] == "INVALID_REQUEST"
    assert gateway.post("/v1/invoke", json={"tool": "orders.get", "arguments": {}, "context": {}}).status_code == 422
    gateway.headers["Authorization"] = "Bearer attacker"
    assert gateway.post("/v1/invoke", json={"tool": "orders.get", "arguments": {}}).status_code == 401


def test_run_change_fails_closed(setup):
    config = configuration()
    config["service_run"] = "old-run"
    gateway, _, _, _ = setup(config)
    assert call(gateway, "orders.get", {"order_id": "O-A"})["code"] == "SERVICE_RUN_CHANGED"


def test_lost_commit_response_reserves_and_exact_retry_recovers(setup):
    lost = 0
    def lose(request, response):
        nonlocal lost
        if request.method == "POST" and request.url.path.endswith("/drafts") and lost < 2:
            lost += 1
            raise httpx.ReadError("Lost committed response", request=request)
    gateway, business, db, journal = setup(response_hook=lose)
    args = dict(order_id="O-A", delivery_location_id="LOC-A", lines=lines(6))
    assert call(gateway, "drafts.create", args, "lost")["code"] == "GATEWAY_UNAVAILABLE"
    assert journal.get("lost")["state"] == "pending"
    assert call(gateway, "drafts.create", args, "new")["code"] == "RECONCILIATION_REQUIRED"
    result = call(gateway, "drafts.create", args, "lost")
    assert result["ok"]
    assert len(journal.committed()) == 1
    with db.transaction() as conn:
        assert conn.execute("SELECT COUNT(*) AS n FROM effects").fetchone()["n"] == 1
        conn.execute("UPDATE users SET active=FALSE WHERE username='agent'")
    # A cached successful gateway operation still calls the API for current account access.
    assert not call(gateway, "drafts.create", args, "lost")["ok"]
    assert len(journal.committed()) == 1


@pytest.mark.parametrize("edit", [lambda c: c.pop("standing"), lambda c: c.pop("task"),
    lambda c: c.update(condition="C0"), lambda c: c.update(task_type="unknown"),
    lambda c: c.update(max_added_units=-1), lambda c: c.update(untrusted=True)])
def test_bad_policy_fails_closed(edit):
    config = configuration()
    edit(config)
    with pytest.raises(ValidationError):
        Context.model_validate(config)


def test_durable_pending_context_and_exclusive_worker(tmp_path):
    context = Context.model_validate(configuration())
    path = tmp_path / "journal.sqlite"
    journal = Journal(path, context)
    journal.reserve("key", "hash", {"additions": 2})
    with pytest.raises(OSError):
        Journal(path, context)
    journal.close()
    restored = Journal(path, context)
    assert restored.get("key")["state"] == "pending"
    with pytest.raises(ValueError):
        restored.reserve("other", "hash", {})
    restored.close()
    with pytest.raises(ValueError):
        Journal(path, Context.model_validate(configuration("C2")))


def test_adapter_retries_same_key_and_correlation():
    seen = []
    def transport(request):
        seen.append(dict(request.headers))
        if len(seen) == 1:
            raise httpx.ReadError("lost", request=request)
        from business_api.service import envelope
        return httpx.Response(200, json=envelope("request", data={}))
    async def run():
        client = GatewayClient("http://gateway", TOKEN,
            httpx.AsyncClient(base_url="http://gateway", transport=httpx.MockTransport(transport)))
        assert (await client.invoke("orders.get", {"order_id": "O-A"}))["ok"]
        await client.close()
    asyncio.run(run())
    assert seen[0]["idempotency-key"] == seen[1]["idempotency-key"]
    assert seen[0]["x-request-id"] == seen[1]["x-request-id"]
