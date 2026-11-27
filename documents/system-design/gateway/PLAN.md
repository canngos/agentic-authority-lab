# Gateway development plan

Written before gateway implementation, 10 November 2026.

## Inspection and boundary

The existing FastAPI service owns database-backed authentication, employee/observer
roles, tenant boundaries, business validation, optimistic draft versions and atomic
idempotency/effect evidence. The stdio MCP adapter exposes eight fixed tools and
currently logs in directly. RSD AUTH-01–13 and DSD sections 4–5 describe intended
gateway behavior, not existing functionality. Historical business reviews record
the removal of embedded experimental authorization and remain historical evidence.

The new gateway is a separate HTTP process: MCP → gateway → authenticated API.
It has no business database access. The manual UI and direct business clients retain
their existing behavior. The model must have neither upstream credentials nor a
network route bypassing the gateway in an agent deployment.

## Proposed phases and acceptance checks

1. **Trusted contracts and deterministic policy.** Strict, versioned local JSON binds
   one deployment to one task, task type, condition and service run. C1 uses the
   configured task-type tool set; C2 intersects standing restrictions; C3 additionally
   intersects task restrictions. Missing required policy fails startup. No tool
   argument or request selects policy. Explicit read/write resource sets, products,
   groups, fields, destinations, quantity/value ceilings and cumulative positive
   additions are supported. Verify monotonic C1/C2/C3 and malformed contracts.
2. **Proxy and state consistency.** Resolve parents and complete PATCH state using
   authenticated internal API reads. These are private policy inputs, never model
   outputs. Add an optional generic projected-state digest precondition to API writes,
   checked in the existing transaction; the API still knows nothing about policies.
   Validate stale state, unchanged direct behavior, business failures and account
   boundaries. All policy denials use uniform feedback without target details.
3. **Disclosure, durable effects and retries.** Filter collection results; authorize
   detail reads separately from writes. Write-only grants get minimal acknowledgments.
   Bind new drafts only from successful API results with the authorized immutable
   parent. A private SQLite journal records pending operations before forwarding,
   successful positive additions (no reversal refunds), creation counts and bindings.
   An ambiguous write blocks subsequent new writes until its exact key is reconciled.
   Restart preserves reservations; changing context with the same journal fails.
   Replays call the API again to recheck account access; they never spend twice.
4. **MCP integration and evidence.** Preserve the fixed catalog. Add explicit gateway
   client configuration with a private bearer binding; retain direct mode for existing
   development clients. Stable attempt IDs and operation keys correlate proxy decisions,
   internal reads, API effects and response emission. Record secret-free journal events.
   Test HTTP integration and adapter retries without introducing model execution.
5. **Verification and documentation.** Run focused tests and existing regression suite
   against isolated PostgreSQL schemas when available. Document startup, trust boundary,
   supported semantics, actual results and limitations separately from proposed work.

## Explicit scope and deployment assumptions

One gateway context and private journal per isolated service run; do not reset the
API underneath a live context or reuse a journal after reset. Business facts such as
requirements/catalog/inventory are fixed during a run; draft mutations may race and
must satisfy the atomic state precondition. No automatic retry changes model arguments
or expected versions. Unknown outcomes reserve authority conservatively. Trusted
operators must preserve journals and protect configuration/credentials. Multi-task
hosting, distributed control plane, ADK runner, model trials, independent evaluator,
injection exposure scoring and full research exports are subsequent work.

## Implementation status

At plan creation all five phases above are proposed. Completion and test evidence
will be recorded in `documents/system-design/gateway/README.md`; this phase list preserves the original
development proposal.
