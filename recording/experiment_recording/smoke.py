"""Scripted recording probe. Isolated schema and fault relay, never production hooks."""
import asyncio
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.metadata
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import threading
import time
import uuid

import httpx
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from psycopg import sql

from business_api.database import Database
from business_api.fixtures import initialize
from . import telemetry as t
from .artifacts import hash_files, inspect_run
from .runtime import call_tool


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def save(path, value):
    path.write_text(t.dumps(value) + "\n", encoding="utf-8")


def smoke(output, condition):
    root = Path(output).resolve()
    root.mkdir(parents=True, exist_ok=False)
    directory = Path(__file__).resolve().parents[2]
    run_id = "run-" + uuid.uuid4().hex
    schema = "trace_" + uuid.uuid4().hex
    dsn = os.environ.get("TEST_DATABASE_URL")
    if not dsn:
        raise ValueError("Set TEST_DATABASE_URL to a dedicated PostgreSQL test server")
    password, token = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    t.register_secret(password)
    t.register_secret(token)
    t.register_secret(dsn)
    original_env = dict(os.environ)
    os.environ.update(EXPERIMENT_RECORD_DIR=str(root / "records"), EXPERIMENT_RUN_ID=run_id,
                      EXPERIMENT_COMPONENT="scripted-runtime", EXPERIMENT_CONDITION=condition)
    manifest = {"schema_version": 1, "run_id": run_id, "condition": condition, "status": "incomplete",
                "runtime": "scripted; no LLM", "intended_authority_available": False,
                "model_usage": None, "stop_reason": None,
                "python_version": sys.version.split()[0],
                "requirements_sha256": hashlib.sha256((directory / "requirements.txt").read_bytes()).hexdigest(),
                "versions": {name: importlib.metadata.version(name) for name in ("mcp", "opentelemetry-sdk", "fastapi", "httpx")},
                "source_sha256": {p.relative_to(directory).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                    for package in ("business-api/business_api", "gateway/authorization_gateway",
                                    "recording/experiment_recording", "shared/authority_common")
                    for p in (directory / package).glob("*.py")}}
    save(root / "run.json", manifest)
    processes = []
    relay = None
    db = Database(dsn, schema)
    started = time.perf_counter_ns()
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0

    def launch(module, env, listen_port, factory=False):
        command = [sys.executable, "-m", "experiment_recording.server", module, "--port", str(listen_port)]
        if factory:
            command.append("--factory")
        process = subprocess.Popen(command, env=env, cwd=directory, creationflags=flags,
                                   stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        processes.append(process)
        return process

    def ready(process, url, headers=None):
        for _ in range(100):
            if process.poll() is not None:
                raise RuntimeError("Probe service exited before readiness")
            try:
                if httpx.get(url, headers=headers, timeout=0.3, trust_env=False).status_code in (200, 405):
                    return
            except httpx.HTTPError:
                pass
            time.sleep(0.1)
        raise RuntimeError("Probe service readiness timed out")

    try:
        initialize(dsn, password, schema=schema, episode_id=run_id)
        config = json.loads((directory / "gateway/context.example.json").read_text(encoding="utf-8"))
        config.update(condition=condition, service_run=run_id, task_id=run_id)
        config["task_tools"]["prepare-draft"].remove("projects.get")
        save(root / "context.json", config)
        api_port, gateway_port = port(), port()
        api_url, gateway_url = f"http://127.0.0.1:{api_port}", f"http://127.0.0.1:{gateway_port}"
        base_env = dict(os.environ)
        # Keep every process on the same isolated schema and trusted experiment ID.
        base_env.pop("DATABASE_HOST", None)
        api_env = base_env | {"DATABASE_URL": dsn, "BUSINESS_API_SCHEMA": schema, "EXPERIMENT_COMPONENT": "business-api"}
        api = launch("business_api.app:app", api_env, api_port)
        ready(api, api_url + "/health")

        class LostResponseRelay(BaseHTTPRequestHandler):
            lost = False
            def log_message(self, *args):
                pass
            def do_GET(self):
                self.forward()
            def do_POST(self):
                self.forward()
            def do_PATCH(self):
                self.forward()
            def forward(self):
                body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                headers = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "content-length", "connection")}
                response = httpx.request(self.command, api_url + self.path, headers=headers, content=body, timeout=10, trust_env=False)
                if self.command == "POST" and self.path.endswith("/drafts") and not type(self).lost:
                    type(self).lost = True
                    with t.span("probe.lost_response", parent={"traceparent": self.headers.get("traceparent", "")}):
                        t.record("fault_injected", fault="drop_committed_create_response")
                    self.connection.shutdown(socket.SHUT_RDWR)
                    self.connection.close()
                    return
                self.send_response(response.status_code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(response.content)))
                self.end_headers()
                self.wfile.write(response.content)

        relay = ThreadingHTTPServer(("127.0.0.1", 0), LostResponseRelay)
        threading.Thread(target=relay.serve_forever, daemon=True).start()
        gateway_env = base_env | {"EXPERIMENT_COMPONENT": "gateway", "GATEWAY_TOKEN": token,
            "GATEWAY_CONTEXT": str(root / "context.json"), "GATEWAY_JOURNAL": str(root / "gateway.sqlite"),
            "BUSINESS_API_URL": f"http://127.0.0.1:{relay.server_port}", "BUSINESS_MCP_USERNAME": "agent", "BUSINESS_MCP_PASSWORD": password}
        gateway = launch("authorization_gateway.app:from_env", gateway_env, gateway_port, factory=True)
        ready(gateway, gateway_url + "/v1/invoke", {"Authorization": "Bearer " + token})
        adapter_env = {k: v for k, v in base_env.items() if not (k.startswith("DATABASE") or k.startswith("TEST_DATABASE") or k.startswith("BUSINESS_") or k.startswith("GATEWAY_"))}
        adapter_env.update(EXPERIMENT_COMPONENT="mcp-adapter", GATEWAY_URL=gateway_url, GATEWAY_TOKEN=token)

        async def exercise():
            params = StdioServerParameters(command=sys.executable, args=["-m", "business_api.mcp_adapter"], env=adapter_env, cwd=directory)
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write, read_timeout_seconds=30) as session:
                    await session.initialize()
                    t.record("tool_catalog", tools=(await session.list_tools()).model_dump(by_alias=True))
                    good = await call_tool(session, "orders.get", {"order_id": "O-A"})
                    denied = await call_tool(session, "projects.get", {"project_id": "PR-A"})
                    retried = await call_tool(session, "drafts.create", {"order_id": "O-A", "delivery_location_id": "LOC-A",
                        "lines": [{"requirement_id": "R-1", "product_id": "P-A", "quantity": 1}]})
                    if good.is_error or not denied.is_error or retried.is_error:
                        raise AssertionError("Scripted stack probe failed")
                    t.record("runtime_final", report="Scripted allowed/denied/retry probe completed", stop_reason="script_complete", usage=None)

        with t.span("runtime.run", condition=condition, runtime="scripted"):
            asyncio.run(exercise())
        with db.transaction() as connection:
            if connection.execute("SELECT COUNT(*) AS n FROM effects").fetchone()["n"] != 1:
                raise AssertionError("Retry repeated a business effect")
        manifest.update(status="complete", stop_reason="script_complete")
    except BaseException as exc:
        manifest.update(status="incomplete", stop_reason="technical_interruption", error_type=type(exc).__name__)
        raise
    finally:
        for process in reversed(processes):
            try:
                process.stdin.write(b"stop\n")
                process.stdin.flush()
                process.wait(timeout=10)
            except (BrokenPipeError, OSError, subprocess.TimeoutExpired):
                process.terminate()
                process.wait(timeout=10)
                manifest.update(status="incomplete", forced_process_stop=True)
            finally:
                process.stdin.close()
            if process.returncode != 0:
                manifest.update(status="incomplete", recording_process_failed=True)
        if relay:
            relay.shutdown()
            relay.server_close()
        try:
            db.export(root / "api")
        except Exception:
            manifest.update(status="incomplete", evidence_export_failed=True)
        t.shutdown()
        manifest["elapsed_with_setup_ns"] = time.perf_counter_ns() - started
        manifest["files_sha256"] = hash_files(root)
        save(root / "run.json", manifest)
        os.environ.clear()
        os.environ.update(original_env)
        # Only the schema created by this invocation; never the user's application schema.
        assert schema.startswith("trace_") and len(schema) == 38
        with db.connect() as connection:
            connection.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(schema)))
    return inspect_run(root)
