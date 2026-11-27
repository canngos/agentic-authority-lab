"""Manual, credential-safe tracing. Local records are authoritative, not sampled."""
import atexit
import base64
from contextlib import contextmanager
from functools import wraps
import inspect
import json
import os
from pathlib import Path
import re
import threading
import time
import uuid

import httpx
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.sampling import ALWAYS_ON
from opentelemetry.sdk.trace.export import SpanExporter, SpanExportResult, SimpleSpanProcessor, BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.common.trace_encoder import encode_spans
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

_recorder = None
_init_lock = threading.Lock()
_secrets = set()
_secret_keys = re.compile(r"password|passwd|authorization|cookie|access.?token|refresh.?token|secret|api.?key|database.?url", re.I)
_propagator = TraceContextTextMapPropagator()


def register_secret(value):
    if isinstance(value, str) and value:
        _secrets.add(value)


def sanitize(value):
    if isinstance(value, dict):
        return {str(k): "[REDACTED]" if _secret_keys.search(str(k)) else sanitize(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [sanitize(v) for v in value]
    if isinstance(value, str):
        for secret in sorted(_secrets, key=len, reverse=True):
            for form in (secret, json.dumps(secret)[1:-1], json.dumps(secret, ensure_ascii=False)[1:-1]):
                value = value.replace(form, "[REDACTED]")
        return re.sub(r"(?i)Bearer\s+[^\s\"']+", "Bearer [REDACTED]", value)
    return value


def dumps(value):
    return json.dumps(sanitize(value), ensure_ascii=False, separators=(",", ":"), default=lambda item: sanitize(str(item)))


def correlation():
    ctx = trace.get_current_span().get_span_context()
    result = {"trace_id": format(ctx.trace_id, "032x"), "span_id": format(ctx.span_id, "016x")} if ctx.is_valid else {}
    recorder = get_recorder()
    if recorder:
        result["run_id"] = recorder.run_id
    return result


def carrier():
    result = {}
    _propagator.inject(result)
    return result


class LocalExporter(SpanExporter):
    def __init__(self, recorder):
        self.recorder = recorder

    def export(self, spans):
        try:
            for item in spans:
                self.recorder.write("otel_span", span=json.loads(item.to_json()))
                target = self.recorder.spool / (format(item.context.span_id, "016x") + ".pb")
                with target.open("xb") as stream:
                    stream.write(encode_spans([item]).SerializeToString())
                    stream.flush()
                    os.fsync(stream.fileno())
            return SpanExportResult.SUCCESS
        except Exception:
            self.recorder.failed = True
            return SpanExportResult.FAILURE


class LangfuseExporter(SpanExporter):
    """Bounded HTTP/protobuf export; never log response bodies, URLs or credentials."""
    def __init__(self, recorder, endpoint, public_key, secret_key):
        self.recorder, self.endpoint = recorder, endpoint
        register_secret(public_key)
        register_secret(secret_key)
        self.auth = "Basic " + base64.b64encode(f"{public_key}:{secret_key}".encode()).decode()
        register_secret(self.auth)

    def export(self, spans):
        ok, status = False, None
        try:
            response = httpx.post(self.endpoint, content=encode_spans(spans).SerializeToString(),
                headers={"Authorization": self.auth, "Content-Type": "application/x-protobuf", "x-langfuse-ingestion-version": "4"},
                timeout=2, follow_redirects=False, trust_env=False)
            status, ok = response.status_code, response.is_success
        except httpx.HTTPError:
            pass
        try:
            self.recorder.write("langfuse_export", ok=ok, status=status, span_count=len(spans))
        except OSError:
            self.recorder.failed = True
        return SpanExportResult.SUCCESS if ok else SpanExportResult.FAILURE


class Recorder:
    def __init__(self, directory, run_id, component):
        self.run_id, self.component = run_id, component
        self.failed = False
        self.lock = threading.Lock()
        self.sequence = 0
        self.instance = component + "-" + str(os.getpid()) + "-" + uuid.uuid4().hex[:8]
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / (self.instance + ".jsonl")
        self.spool = directory / "otlp" / self.instance
        self.spool.mkdir(parents=True)
        self.provider = TracerProvider(resource=Resource({"service.name": component}), sampler=ALWAYS_ON, shutdown_on_exit=False)
        self.provider.add_span_processor(SimpleSpanProcessor(LocalExporter(self)))
        endpoint = os.environ.get("LANGFUSE_OTLP_ENDPOINT")
        if endpoint:
            public, secret = os.environ.get("LANGFUSE_PUBLIC_KEY"), os.environ.get("LANGFUSE_SECRET_KEY")
            if not public or not secret:
                raise ValueError("Langfuse endpoint requires private project keys")
            self.provider.add_span_processor(BatchSpanProcessor(LangfuseExporter(self, endpoint, public, secret),
                schedule_delay_millis=500, max_export_batch_size=64))
        self.tracer = self.provider.get_tracer("authority-lab", "1")
        self.write("recorder_started", remote_export=bool(endpoint))

    def write(self, kind, **data):
        if self.failed:
            raise OSError("Local experiment recording failed")
        with self.lock:
            self.sequence += 1
            row = dict(schema_version=1, run_id=self.run_id, component=self.component,
                       instance=self.instance, sequence=self.sequence, time_ns=time.time_ns(),
                       monotonic_ns=time.perf_counter_ns(), kind=kind, **data)
            with self.path.open("a", encoding="utf-8", newline="\n") as stream:
                stream.write(dumps(row) + "\n")
                stream.flush()
                os.fsync(stream.fileno())

    def close(self):
        self.provider.force_flush(timeout_millis=5000)
        self.provider.shutdown()
        self.write("recorder_closed")


def get_recorder():
    global _recorder
    if _recorder is not None or not os.environ.get("EXPERIMENT_RECORD_DIR"):
        return _recorder
    with _init_lock:
        if _recorder is None:
            for key, value in os.environ.items():
                if _secret_keys.search(key) or key == "GATEWAY_TOKEN":
                    register_secret(value)
            _recorder = Recorder(os.environ["EXPERIMENT_RECORD_DIR"], os.environ["EXPERIMENT_RUN_ID"], os.environ["EXPERIMENT_COMPONENT"])
            atexit.register(shutdown)
    return _recorder


def shutdown():
    global _recorder
    if _recorder:
        current, _recorder = _recorder, None
        current.close()


def record(kind, **data):
    recorder = get_recorder()
    if recorder:
        recorder.write(kind, correlation=correlation(), **data)


@contextmanager
def span(name, parent=None, **attributes):
    recorder = get_recorder()
    if recorder is None:
        yield trace.get_current_span()
        return
    incoming = parent.get("traceparent", "") if isinstance(parent, dict) else ""
    if not isinstance(incoming, str):
        incoming = ""
    context = _propagator.extract({"traceparent": incoming}) if parent is not None else None
    attrs = {"experiment.run_id": recorder.run_id, "session.id": recorder.run_id,
             "langfuse.session.id": recorder.run_id,
             "langfuse.trace.metadata.run_id": recorder.run_id,
             "langfuse.trace.metadata.condition": os.environ.get("EXPERIMENT_CONDITION", "unspecified"),
             "langfuse.observation.type": "tool" if name in ("mcp.tool", "runtime.tool") else "span", **sanitize(attributes)}
    with recorder.tracer.start_as_current_span(name, context=context, attributes=attrs,
            record_exception=False, set_status_on_exception=False) as active:
        record("span_started", name=name)
        started = time.perf_counter_ns()
        outcome = "ok"
        try:
            yield active
        except BaseException as exc:
            outcome = type(exc).__name__
            active.set_attribute("error.type", outcome)
            raise
        finally:
            elapsed = time.perf_counter_ns() - started
            active.set_attribute("duration.monotonic_ns", elapsed)
            record("span_finished", name=name, duration_ns=elapsed, outcome=outcome)
    if recorder.failed:
        raise OSError("Local span persistence failed")


def traced(name):
    def decorate(function):
        if inspect.iscoroutinefunction(function):
            @wraps(function)
            async def asynchronous(*args, **kwargs):
                with span(name):
                    return await function(*args, **kwargs)
            return asynchronous
        @wraps(function)
        def synchronous(*args, **kwargs):
            with span(name):
                return function(*args, **kwargs)
        return synchronous
    return decorate


def payload(kind, value):
    record(kind, value=value)
    active = trace.get_current_span()
    if active.is_recording():
        active.set_attribute("langfuse.observation." + ("input" if kind.endswith("arguments") else "output"), dumps(value))


def annotate(**attributes):
    active = trace.get_current_span()
    if active.is_recording():
        for key, value in sanitize(attributes).items():
            active.set_attribute("langfuse.observation.metadata." + key, value)


class TraceMiddleware:
    """HTTP context only; request headers and authentication payloads are never captured."""
    def __init__(self, app, name):
        self.app, self.name = app, name

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/v1/"):
            return await self.app(scope, receive, send)
        parent = {"traceparent": v.decode("ascii", errors="ignore") for k, v in scope.get("headers", []) if k.lower() == b"traceparent"}
        with span(self.name, parent=parent):
            await self.app(scope, receive, send)
