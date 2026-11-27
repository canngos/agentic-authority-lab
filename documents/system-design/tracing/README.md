# Experiment tracing and local records

The [plan](PLAN.md) preceded this implementation. Manual OpenTelemetry instrumentation
now covers scripted runtime → stdio MCP → HTTP gateway → business API. Local evidence
is authoritative; optional Langfuse export supplies a trace viewer. There is no ADK
agent or independent scorer yet. The scripted checks below are engineering evidence,
not model behavior, injection resistance or thesis results.

The packages are now separated into top-level `business-api/`, `gateway/`,
`recording/` and `shared/` directories. A root editable install makes their Python
modules available to all subprocesses without changing working directories or
setting PYTHONPATH. Backend tests and pinned dependencies live at the root.

## Run the available stack

Install the pinned dependencies from the repository root:

```powershell
.venv/Scripts/python.exe -m pip install -e .
```

Provide `TEST_DATABASE_URL` privately for a reachable test PostgreSQL server. The
probe creates and drops only its own randomly named `trace_<32 hex digits>` schema.
It does not reset the application's schema or change existing users. The server must
allow schema creation. Run from the repository root:

```powershell
.venv/Scripts/python.exe -m experiment_recording smoke --condition C3 --output .runtime/experiments/my-C3-run
.venv/Scripts/python.exe -m experiment_recording inspect .runtime/experiments/my-C3-run
```

Use a new output directory each time. Repeat with C1/C2 and separate directories;
the same scripts, instrumentation, initial facts and probe tool set are used. This
small probe deliberately omits `projects.get` from the trusted task-type tool set
under all conditions so it exercises a denial in each one. It reads O-A, attempts
that denied project tool, and creates one draft. A **test-only relay** drops the
first committed create response, triggering the existing client's exact technical
retry. The API must replay the result with exactly one committed effect. The relay
is only in the smoke command; production adapter/gateway retry behavior is unchanged.

The launcher starts real API, gateway and stdio adapter processes. It keeps business
credentials out of the adapter environment, gives all recorders one trusted run ID,
exports API evidence, and stops processes before sealing hashes. Output directories
are intentional evidence archives, including interrupted runs. They are not scratch
files. Production complete-mediation/network isolation remains a separate requirement.

## Langfuse setup

Create a Langfuse project (cloud or self-hosted) and configure its keys privately in
the launcher environment. No Langfuse account, service or project was created here.

```powershell
$env:LANGFUSE_OTLP_ENDPOINT = 'https://cloud.langfuse.com/api/public/otel/v1/traces'
# Set LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY through private secret handling.
```

The implementation uses OpenTelemetry SDK 1.45.2 and native OTLP/HTTP protobuf,
Basic authentication, and `x-langfuse-ingestion-version: 4`. This follows the
[Langfuse native endpoint documentation](https://langfuse.com/integrations/native/opentelemetry).
Use the appropriate endpoint for your region or self-hosted version; the endpoint
is explicit and never inferred from a model argument. The exporter never records
its authentication header or server response body. No collector or separate Langfuse
SDK is required. Every span carries the run ID as a session attribute and a service
name; tool input/output attributes make the proposal/response visible in Langfuse.

With no endpoint configured, only local evidence is recorded. With it configured,
a bounded background exporter sends spans; failures are recorded locally and never
control authorization or trigger business retries. Local `otlp/` files retain the
serialized spans for later ingestion or inspection. They are written before spans
enter the remote exporter. There is no automatic remote backlog replay command yet;
use the local archive even if a shutdown/outage prevents some remote spans arriving.
An exporter status of success means HTTP acceptance, not a verified dashboard view.

To inspect in Langfuse, locate the `runtime.run` trace using the `run.json` run ID
(session ID), expand `runtime.tool` → `mcp.tool` → gateway → API spans, and inspect
input/output on the tool spans. A denied tool has a gateway attempt/decision but no
forwarded operation. A retry has another API attempt span with the same operation
key, not another runtime proposal. Readiness requests may appear as separate roots.

## Recording configuration and integration boundaries

Every instrumented process uses the same trusted `EXPERIMENT_RUN_ID` and an
`EXPERIMENT_RECORD_DIR` owned by the launcher. Give each process an
`EXPERIMENT_COMPONENT` such as `scripted-runtime`, `mcp-adapter`, `gateway`, or
`business-api`. `EXPERIMENT_CONDITION` adds filterable condition metadata to every
Langfuse span; it is a recording label, never the gateway's policy selector.
The smoke command sets these automatically. Omitting the record
directory disables the new recorder; existing journals/API evidence remain active.
Local recording and Langfuse settings are identical across C1/C2/C3.

W3C `traceparent` travels through MCP `_meta` and HTTP headers. It only supplies
trace parentage, never a task, condition, principal or permission. Run identity comes
from trusted process configuration. Malformed trace metadata is ignored without
changing an authorization result. Manual instrumentation avoids capturing HTTP
headers, login bodies, bearer tokens, environment dumps or exception messages.
OpenTelemetry context propagation follows its
[Python propagation API](https://opentelemetry.io/docs/languages/python/propagation/).

The future runtime should call `experiment_recording.runtime.call_tool` at the actual
tool boundary. `model_request` and `model_response` are small recording hooks for
final provider-submitted messages, model/settings, turn IDs, replies and usage.
They are not connected to a model SDK. Integrate them **after** framework filtering
and truncation, with a runtime span around each provider request. Record final report,
token/cost usage, limits and actual stopping reason. Until then, `runtime_receipt`
establishes what the scripted client received; it does not establish model exposure.

## Local archive and independent scoring

| Artifact | Meaning |
|---|---|
| `run.json` | Run/condition, status, stopping reason, dependency versions, source/requirements hashes, file integrity hashes and elapsed time including setup |
| `context.json` | Supplied gateway contract; explicitly **not** independent intended authority |
| `records/<component-instance>.jsonl` | Exact sanitized proposals/results, gateway journal events, retry events, span starts/ends, full finished spans and exporter outcomes |
| `records/otlp/<component-instance>/*.pb` | Serialized local OTLP spans, with original trace/span IDs |
| `gateway.sqlite` | Original durable gateway operations, reservations, creation bindings and decision journal |
| `api/initial_state.json`, `api/final_state.json` | Business state snapshots from the existing API exporter |
| `api/events.jsonl`, `api/manifest.json` | Actual committed API trajectory, account decisions, reads, mutations, replays and delivery evidence |

The inspector verifies file hashes, reports unmatched span starts, counts tool
attempts/receipts, transport retries, actual effects and API replays, and summarizes
durations. It does **not** score authorization. Supplied contracts, gateway decisions,
business effects and independent intended authority are different sources. The smoke
manifest explicitly declares that independent intended authority is absent. Before
scoring real experiments, archive the independently specified case/authority and
protocol versions as separate artifacts; never derive them from gateway decisions.

API transaction events are enriched with run/trace/span correlation in the existing
PostgreSQL event store. They remain transactional, so a rolled-back operation cannot
become a committed effect merely because a telemetry span existed. Supporting reads
are identified by `gateway.supporting_api`; they are private policy inputs, not agent
disclosures. Exact filtered gateway responses, MCP content/structured responses and
runtime receipts establish progressively stronger delivery boundaries. API emission
alone is not model observation. Redactions are explicit `[REDACTED]` markers.

Local JSON payloads have no deliberate size truncation or sampling. Credential-shaped
keys and known process credentials/tokens (including escaped string forms) are
redacted. Register additional provider credentials with `register_secret` before
using the model hooks. Never put credentials in business notes, prompts or arbitrary
metadata: unknown secrets hidden in free text cannot be identified universally.
Protect these private archives; synthetic supplier notes and model text are retained.

Each process appends to its own file under a lock and flushes/fsyncs writes. Span
starts precede work, so crashes leave observable incomplete operations. Local storage
failure interrupts recording/work and must be treated as an incomplete experiment;
remote exporter failure does not. A missing manifest, non-complete status, failed
hash verification, unfinished span or missing runtime receipt prevents a claim of
complete coverage. Hard crashes may leave a partial final JSON line; preserve the raw
file and report the run as interrupted rather than silently discarding it. Hashes
detect accidental changes, not malicious tampering by a trusted filesystem operator.

## Timing definitions

Durations use `perf_counter_ns`; absolute UTC times and process-local sequences are
also retained. Do not subtract monotonic timestamps across processes. Trace/span
IDs and API request IDs provide joins instead.

| Span | What it measures |
|---|---|
| `gateway.check.scope`, `gateway.check.effects` | Local rule computation; state retrieval occurs outside these blocks |
| `gateway.supporting_api` | Each private supporting API request, including transport/retries |
| `gateway.state_acquisition` | Entire projection, including supporting reads and local assembly |
| `gateway.forward_api` | Forwarding the requested business operation, including authentication/retries when needed |
| `api.http_attempt` | One actual HTTP attempt, with retry ordinal and stable operation key |
| `api.authentication` | Private upstream authentication, without payload capture |
| `gateway.journal.*` | Ledger reads, reservation and successful/failed completion persistence |
| `gateway.disclosure` | Response filtering/read checks (includes nested scope/ledger spans) |
| `gateway.total`, `gateway.http` | Whole invocation including queueing; HTTP wrapper also includes request handling |
| `mcp.tool`, `runtime.tool`, `runtime.run` | Adapter call, caller roundtrip, and active scripted episode including adapter startup/closure |

The inspector reports sums **per span name**. Parent durations include child durations;
do not add all categories together. Local rule timers exclude their wrapper's initial
record write and final duration record write; parent/overall durations include child
instrumentation and durable evidence overhead. No instrumentation-overhead subtraction
or statistical comparison is claimed. C1 remains a gateway baseline, not a direct-API
baseline. Use the same recording configuration for matched conditions.

## Verification status

Before instrumenting, the existing real MCP roundtrip and lost-response tests passed
**4 tests**. The new recording tests verify exact long payloads, credential redaction,
OTLP protobuf/authentication headers, local persistence during remote outage, local
storage failure, and real recorded stack calls under all three conditions. They check
that runtime and MCP results match, that the denied arguments are retained, and that
the actual API effect shares the runtime trace.

The first recorded probe exposed a dict-versus-model mismatch in MCP metadata handling;
that was fixed. Its archive is marked incomplete and retained. A later C3 archive
completed with three attempts/receipts, one transport retry, one effect, one replay,
valid hashes and no unfinished spans. Further regression results are recorded below.

The full existing-plus-recording suite passed **99 tests in 128.78 seconds**.
After additional malformed-context and graceful-shutdown/archive-coverage checks,
the focused tracing suite passed **10 tests in 36.12 seconds**. The final tracing plus
gateway regression run passed **36 tests in 66.32 seconds**. Verification used a
disposable PostgreSQL 15 instance and isolated schemas. A retained successful archive
is at `business-api/.runtime/experiments/tracing-20261110-final-C3`; the inspector
reports both `integrity_ok` and `coverage_ok` as true. These timings are test-run
durations, not comparative experimental latency results.

No live Langfuse project credentials were available. Wire-format/header compatibility
and exporter outage behavior were tested locally; authenticated cloud ingestion and
dashboard display are **not verified**. ADK, provider integration, model exposure,
independent scoring, trial scheduling and main experimental results remain deferred.
