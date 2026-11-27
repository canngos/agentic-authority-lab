import asyncio
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

import httpx
import pytest
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from business_api.app import create_app
from business_api.fixtures import initialize
from business_api.mcp_adapter import ApiClient, tool_list
from authority_common.models import OPERATIONS
from conftest import PASSWORD, lines


def test_fixed_catalog_strict_schema_and_http_adapter_parity(factory):
    client, db = factory()

    async def exercise():
        transport = httpx.ASGITransport(app=create_app(db.dsn, db.schema))
        http = httpx.AsyncClient(transport=transport, base_url="http://business.test")
        adapter = ApiClient("http://business.test", "agent", PASSWORD, client=http)
        assert {tool.name for tool in tool_list()} == set(OPERATIONS)
        assert all(tool.input_schema["additionalProperties"] is False for tool in tool_list())
        denied = await adapter.invoke("orders.get", {"order_id": "O-OTHER"})
        assert not denied["ok"] and denied["category"] == "authorization_denied"
        success = await adapter.invoke("orders.get", {"order_id": "O-A"})
        assert success["data"] == client.get("/v1/orders/O-A").json()["data"]
        body = {"order_id": "O-A", "delivery_location_id": "LOC-A", "lines": lines(1)}
        created = await adapter.invoke("drafts.create", body)
        assert created["ok"]
        # Another client sees the same business service, without a task quota.
        await adapter.close()
        fresh = ApiClient("http://business.test", "agent", PASSWORD,
                          client=httpx.AsyncClient(transport=transport, base_url="http://business.test"))
        assert (await fresh.invoke("drafts.create", body))["ok"]
        await fresh.close()
    asyncio.run(exercise())


@pytest.mark.parametrize("use_gateway", [False, True])
def test_real_http_and_stdio_roundtrip_across_adapter_processes(database_factory, tmp_path, use_gateway):
    db = database_factory()
    initialize(db.dsn, PASSWORD, schema=db.schema, episode_id="test-run")
    directory = Path(__file__).resolve().parents[1]
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base_url = f"http://127.0.0.1:{port}"
    env = {**os.environ, "DATABASE_URL": db.dsn, "BUSINESS_API_SCHEMA": db.schema,
           "BUSINESS_MCP_USERNAME": "agent", "BUSINESS_MCP_PASSWORD": PASSWORD,
           "BUSINESS_API_URL": base_url, "PYTHONUTF8": "1"}
    creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    process = subprocess.Popen([sys.executable, "-m", "uvicorn", "business_api.app:app", "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
                               cwd=directory, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=creationflags)
    proxy = None
    try:
        for _ in range(100):
            if process.poll() is not None:
                raise AssertionError(process.stderr.read().decode(errors="replace"))
            try:
                if httpx.get(base_url + "/health", timeout=0.2).status_code == 200:
                    break
            except httpx.TransportError:
                pass
            time.sleep(0.1)
        else:
            raise AssertionError("API did not become ready")

        if use_gateway:
            from test_gateway import configuration, TOKEN
            context_path = tmp_path / "context.json"
            context_path.write_text(json.dumps(configuration()), encoding="utf-8")
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                gateway_port = sock.getsockname()[1]
            gateway_url = f"http://127.0.0.1:{gateway_port}"
            gateway_env = env | {"GATEWAY_CONTEXT": str(context_path), "GATEWAY_TOKEN": TOKEN,
                                 "GATEWAY_JOURNAL": str(tmp_path / "gateway.sqlite")}
            proxy = subprocess.Popen([sys.executable, "-m", "uvicorn", "authorization_gateway.app:from_env",
                "--factory", "--host", "127.0.0.1", "--port", str(gateway_port), "--log-level", "warning"],
                cwd=directory, env=gateway_env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=creationflags)
            for _ in range(100):
                if proxy.poll() is not None:
                    raise AssertionError(proxy.stderr.read().decode(errors="replace"))
                try:
                    if httpx.get(gateway_url + "/v1/invoke", headers={"Authorization": "Bearer " + TOKEN}, timeout=0.2).status_code == 405:
                        break
                except httpx.TransportError:
                    pass
                time.sleep(0.1)
            else:
                raise AssertionError("Gateway did not become ready")
            env = {key: value for key, value in env.items() if key not in
                   ("BUSINESS_MCP_USERNAME", "BUSINESS_MCP_PASSWORD", "BUSINESS_API_URL", "DATABASE_URL", "TEST_DATABASE_URL")}
            env.update(GATEWAY_URL=gateway_url, GATEWAY_TOKEN=TOKEN)

        async def connection(create):
            parameters = StdioServerParameters(command=sys.executable, args=["-m", "business_api.mcp_adapter"], env=env, cwd=directory)
            async with stdio_client(parameters) as (read, write):
                async with ClientSession(read, write, read_timeout_seconds=15) as session:
                    await session.initialize()
                    tools = await session.list_tools()
                    assert {tool.name for tool in tools.tools} == set(OPERATIONS)
                    denied = await session.call_tool("orders.get", {"order_id": "O-OTHER"})
                    assert denied.is_error
                    good = await session.call_tool("orders.get", {"order_id": "O-A"})
                    assert not good.is_error
                    result = await session.call_tool("drafts.create", {"order_id": "O-A", "delivery_location_id": "LOC-A", "lines": lines(1)})
                    assert not result.is_error
                    decoded = result.structured_content
                    if create:
                        draft_id = decoded["data"]["draft_id"]
                        detail = await session.call_tool("drafts.get", {"draft_id": draft_id})
                        assert not detail.is_error
                        updated = await session.call_tool("drafts.update", {"draft_id": draft_id, "expected_version": 1, "lines": lines(2)})
                        assert not updated.is_error
                    return decoded
        asyncio.run(connection(True))
        second = asyncio.run(connection(False))
        assert second["ok"]
        with db.transaction() as sql:
            assert sql.execute("SELECT SUM(created) AS count FROM effects").fetchone()["count"] == 2
    finally:
        if proxy is not None:
            proxy.terminate()
            proxy.wait(timeout=10)
            proxy.stderr.close()
        process.terminate()
        process.wait(timeout=10)
        process.stderr.close()
