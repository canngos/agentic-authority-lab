# Tracing and experiment recording plan

Proposed before implementation, 10 November 2026. Sources: agreed study design
(8 November), gateway thesis-alignment review (10 November), existing MCP transport,
gateway journal and transactional PostgreSQL evidence. No ADK runtime currently exists.

## Development phases

1. **Baseline and record contract.** Verify an allowed operation, denied attempt and
   exact technical retry against the existing stack. Define one trusted run ID,
   W3C trace context, distinct tool attempts and transport retries. Keep supplied
   policy separate from intended authority; never infer scoring truth from decisions.
2. **Local recording and OpenTelemetry.** Add a small shared manual instrumentation
   module. Persist complete sanitized JSON events and finished spans locally, without
   sampling or payload truncation. Use per-process append-only files with durable
   writes, explicit run completion and integrity manifests. Record starts before work
   so interrupted calls remain detectable. Export OTLP/HTTP spans to Langfuse optionally;
   preserve local records and identify export failure when unavailable. Never capture
   HTTP headers, login bodies/tokens, environment dumps or exception messages.
3. **Instrument the available stack.** Propagate context through MCP request metadata
   and HTTP traceparent. Record exact proposed arguments, filtered MCP results,
   gateway decisions, API request IDs, retry ordinal/key and actual transactional
   service evidence. Distinguish private supporting reads from forwarded operations.
   Measure pure rule checks, state acquisition, upstream HTTP attempts, gateway total
   and runtime elapsed time separately with monotonic clocks. Use identical hooks
   across C1/C2/C3; do not change enforcement predicates or retry policy.
4. **Scripted experiment recorder.** Provide a maintained command that launches the
   existing stack in an isolated test schema and executes a scripted allowed call,
   denied call and deliberately lost-response retry through stdio MCP. Archive
   context/version metadata, initial/final API state and events, gateway journal,
   exact runtime receipts and completion status. Provide an inspect command that
   verifies hashes and summarizes evidence without scoring it. Future ADK integration
   must additionally capture final submitted model inputs, outputs, usage, final
   report and stopping reason; scripted receipts are not model exposure.
5. **Verify and document.** Test propagation, exact payloads, redaction, timing,
   effects versus replay, exporter outage, C1/C2/C3 parity and existing regressions.
   Document startup, Langfuse configuration, local run inspection, incomplete records,
   limitations and actual verification separately from this proposed phase list.

## Proportionate design decisions

Use the OpenTelemetry Python SDK and native OTLP/HTTP endpoint supported by Langfuse,
without another collector/service or full experiment platform. Local files plus the
existing SQLite/PostgreSQL evidence are authoritative; Langfuse is a viewing backend.
No automatic framework/HTTP instrumentation, which could capture credentials. Payloads
are exact except deliberate secret redaction; redaction is visible and documented.
Local storage failure marks an experiment incomplete and interrupts recording; remote
export failure must never interrupt business work. Preserve interrupted artifacts.
Trace context is correlation only and cannot supply authorization context. Do not add
scoring, scenario generation, ADK orchestration or production deployment features.

## Status

All phases are proposed at creation. Completed behavior and measured verification
will be recorded in `documents/system-design/tracing/README.md`.
