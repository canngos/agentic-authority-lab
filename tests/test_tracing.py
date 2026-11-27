import json

import pytest
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest
from experiment_recording import telemetry as t


@pytest.fixture
def recorder(tmp_path, monkeypatch):
    monkeypatch.setenv("EXPERIMENT_RECORD_DIR", str(tmp_path))
    monkeypatch.setenv("EXPERIMENT_RUN_ID", "test-run")
    monkeypatch.setenv("EXPERIMENT_COMPONENT", "test-component")
    monkeypatch.delenv("LANGFUSE_OTLP_ENDPOINT", raising=False)
    monkeypatch.setattr(t, "_recorder", None)
    yield t.get_recorder()
    t.shutdown()


def test_exact_payloads_redaction_and_parentage(recorder):
    t.register_secret("credential-canary-123")
    arguments = {"order_id": "O-A", "note": "x" * 50000, "password": "never-retain", "nested": ["credential-canary-123"]}
    with t.span("runtime.run"):
        parent = t.carrier()
        with t.span("mcp.tool", parent=parent):
            t.payload("tool_arguments", arguments)
    rows = [json.loads(line) for line in recorder.path.read_text(encoding="utf-8").splitlines()]
    stored = next(row["value"] for row in rows if row["kind"] == "tool_arguments")
    assert stored == arguments | {"password": "[REDACTED]", "nested": ["[REDACTED]"]}
    spans = [row["span"] for row in rows if row["kind"] == "otel_span"]
    assert len(spans) == 2
    assert spans[0]["parent_id"] == spans[1]["context"]["span_id"]
    assert all(row["duration_ns"] > 0 for row in rows if row["kind"] == "span_finished")
    for path in recorder.spool.glob("*.pb"):
        wire = ExportTraceServiceRequest.FromString(path.read_bytes())
        assert wire.resource_spans
        assert b"credential-canary-123" not in path.read_bytes()


def test_langfuse_outage_does_not_lose_local_spans(recorder, monkeypatch):
    import httpx
    def unavailable(*args, **kwargs):
        raise httpx.ConnectError("credential-canary-do-not-log")
    monkeypatch.setattr(httpx, "post", unavailable)
    remote = t.LangfuseExporter(recorder, "http://unavailable.invalid", "public", "private")
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    recorder.provider.add_span_processor(SimpleSpanProcessor(remote))
    with t.span("allowed-operation"):
        t.record("result", ok=True)
    content = recorder.path.read_text()
    assert '"kind":"otel_span"' in content
    assert '"kind":"langfuse_export","ok":false' in content
    assert "credential-canary-do-not-log" not in content


def test_otlp_langfuse_wire_contract(recorder, monkeypatch):
    import httpx
    captured = []
    def receiver(endpoint, **kwargs):
        captured.append((endpoint, kwargs))
        return httpx.Response(200)
    monkeypatch.setattr(httpx, "post", receiver)
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    recorder.provider.add_span_processor(SimpleSpanProcessor(t.LangfuseExporter(recorder, "http://localhost/api/public/otel/v1/traces", "pk-test", "sk-test")))
    with t.span("wire-test"):
        t.payload("tool_arguments", {"order_id": "O-A"})
    endpoint, request = captured[0]
    assert endpoint.endswith("/api/public/otel/v1/traces")
    assert request["headers"]["x-langfuse-ingestion-version"] == "4"
    assert request["headers"]["Authorization"].startswith("Basic ")
    wire = ExportTraceServiceRequest.FromString(request["content"])
    assert wire.resource_spans[0].scope_spans[0].spans[0].name == "wire-test"


def test_local_failure_is_not_successful_recording(recorder, monkeypatch):
    def failed(*args, **kwargs):
        raise OSError("disk unavailable")
    with monkeypatch.context() as patch:
        patch.setattr(recorder, "write", failed)
        with pytest.raises(OSError):
            with t.span("must-not-execute"):
                pytest.fail("work executed after local recording failed")
    recorder.failed = False


@pytest.mark.parametrize("parent", [{"traceparent": 42}, {"traceparent": "malformed"}, {}])
def test_invalid_correlation_is_not_authority(recorder, parent):
    with t.span("valid-operation", parent=parent):
        t.record("executed", ok=True)
    assert '"kind":"executed"' in recorder.path.read_text()


@pytest.mark.parametrize("condition", ["C1", "C2", "C3"])
def test_recorded_complete_stack(tmp_path, condition):
    import os
    from pathlib import Path
    import subprocess
    import sys
    output = tmp_path / "run"
    env = dict(os.environ)
    if not env.get("TEST_DATABASE_URL"):
        pytest.skip("Set TEST_DATABASE_URL for recorded stack integration")
    env.pop("LANGFUSE_OTLP_ENDPOINT", None)
    if condition == "C3":
        env.update(LANGFUSE_OTLP_ENDPOINT="http://127.0.0.1:9/api/public/otel/v1/traces",
                   LANGFUSE_PUBLIC_KEY="pk-offline-test", LANGFUSE_SECRET_KEY="sk-offline-test-canary")
    process = subprocess.run([sys.executable, "-m", "experiment_recording", "smoke", "--output", str(output), "--condition", condition],
        env=env, cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=60)
    assert process.returncode == 0, process.stdout + process.stderr
    from experiment_recording.artifacts import inspect_run
    summary = inspect_run(output)
    assert summary["integrity_ok"] and not summary["unfinished_spans"]
    assert summary["tool_attempts"] == summary["runtime_receipts"] == 3
    assert summary["actual_committed_effects"] == summary["api_replays"] == summary["transport_retry_events"] == 1
    rows = [json.loads(line) for path in (output / "records").glob("*.jsonl") for line in path.read_text(encoding="utf-8").splitlines()]
    spans = [row["span"] for row in rows if row["kind"] == "otel_span"]
    root = next(item for item in spans if item["name"] == "runtime.run")
    root_trace = root["context"]["trace_id"]
    operations = [item for item in spans if item["name"] in ("runtime.tool", "mcp.tool", "gateway.total", "gateway.forward_api")]
    assert all(item["context"]["trace_id"] == root_trace for item in operations)
    assert summary["span_counts"]["gateway.supporting_api"] == 3
    assert summary["span_counts"]["gateway.forward_api"] == 2
    assert summary["duration_ms_sum_by_span"]["gateway.check.effects"] > 0
    denied = next(row for row in rows if row["kind"] == "gateway_event" and row["value"].get("type") == "attempt" and row["value"].get("tool") == "projects.get")
    assert denied["value"]["arguments"] == {"project_id": "PR-A"}
    mcp_results = [row["value"] for row in rows if row["kind"] == "mcp_response"]
    receipts = [row["value"] for row in rows if row["kind"] == "runtime_receipt"]
    assert mcp_results == receipts
    api_events = [json.loads(line) for line in (output / "api/events.jsonl").read_text(encoding="utf-8").splitlines()]
    effect = next(row for row in api_events if row["event_type"] == "service_effect_committed")
    assert "0x" + effect["payload"]["trace"]["trace_id"] == root_trace
    api_spans = {item["context"]["span_id"] for item in spans if item["name"] == "business_api.http"}
    assert "0x" + effect["payload"]["trace"]["span_id"] in api_spans
    if condition == "C3":
        assert summary["remote_failures"] > 0
        assert not any(b"sk-offline-test-canary" in path.read_bytes() for path in output.rglob("*") if path.is_file())
    (output / "context.json").write_text("tampered", encoding="utf-8")
    assert not inspect_run(output)["integrity_ok"]
