# Gateway thesis-alignment review

10 November 2026. Review of the implemented gateway against the current study direction; not a production security certification or empirical model evaluation.

## Verdict

**The implementation remains aligned with Candidate B and is ready to serve as the basis for the first complete evaluation case.** No blocking architectural mismatch was found in the inspected paths. The gateway is a separate process, the business API retains common account/business rules, and C1/C2/C3 are implemented as nested restrictions within the same gateway. Do not treat passing software tests as proof that the research experiment is ready or that task-bound permissions improve model outcomes.

The next milestone should be a precisely specified case, independent scoring, and one agent running through each condition. Broader production features are not needed to strengthen the MSc scope.

## Inspection and fresh verification

Read the gateway plan, implementation guide, example contract, all six gateway Python modules, the changed business API/adapter paths, and gateway/MCP tests. Compared these with the 8 November agreed study design, current RSD/DSD, and the earlier evaluation walkthrough.

The configured database could not be reached (connection timeout). Rather than reset or modify the live database, this review launched a disposable PostgreSQL 15 Alpine container using an already available image, a loopback-only dynamically assigned port, and temporary database storage. Tests used their existing isolated-schema fixtures.

**Fresh full-suite result: 92 passed in 94.82 seconds.** This includes business regressions and real stdio MCP → HTTP gateway → HTTP API integration. No LLM requests were made. No application implementation was changed during this review. The disposable test container was stopped and automatically removed. Automatic approval review blocked both the recursive cleanup and a narrower file-by-file cleanup with the reason “blocked by policy”; this review's outputs remain in `tmp/review-20261110-pytest` and `tmp/review-20261110-cache`. Previous work artifacts were not modified.

## What is correctly aligned

| Study requirement | Observed implementation/evidence |
|---|---|
| Same underlying business service and account rules | Conditions live in the gateway; API authentication, tenant/role access, stock, compatibility, versions and idempotency remain common |
| C1/C2/C3 nested restrictions | `Context.layers` selects no additional layer, standing layer, or standing plus task layers; C3 adds cumulative/create checks |
| Stable model-visible tool catalog | The MCP adapter exposes the same eight tools; calls are evaluated at execution |
| Trusted permission input | Launcher loads strict local context; model arguments cannot select condition/task/permissions; a private token binds gateway access |
| Credentials outside tool arguments | In gateway mode the adapter needs only gateway URL/token; upstream business credentials live in the gateway process |
| Task-external but account-valid actions remain expressible | Wrong-task D-B update succeeds in C1/C2 and is denied in C3 under the test policies |
| Standing restrictions can add protection | A 21-unit standing-ceiling probe succeeds in C1 but is blocked in C2/C3 under the test policies |
| Trusted dynamic bindings | New-draft grants originate from successful service results recorded in the journal |
| Stateful effect limits | Durable positive-addition/create ledger; decreases do not refund additions; exact replay does not spend twice |
| Uncertain outcomes handled conservatively | Pending reservation survives ambiguity/restart and prevents a new write until reconciliation |
| Response disclosure considered | Catalog/list filtering, detail checks, and minimal write acknowledgments when full detail is not permitted |
| Concurrent state mismatch considered | Generic API precondition rejects a changed priced projection inside the API transaction; expected draft versions remain authoritative |

The SQLite journal is separate gateway state, not a return to SQLite as the business database. Sharing installed request schemas and pure helpers does not make the gateway an API-embedded policy engine. It does, however, limit claims of implementation independence; the future evaluator should not simply reuse these same enforcement predicates.

## Findings and decisions needed before the main experiment

### 1. Qualify the claim that no API changes are needed

**Observed:** `ApiClient.invoke` now sends `X-Business-State` and `X-Service-Run`; `service.execute` validates these optional preconditions. The projected-state check is inside the locked write transaction. Existing direct callers can omit the headers and retain normal behavior.

**Implication:** Authorization rules remain external, but this implementation did extend the API. The consistency property demonstrated by these tests depends on API support for the preconditions. Do not describe this as a demonstrated drop-in gateway for an arbitrary unchanged company API.

**Recommended wording:** “The gateway externalizes agent-specific authorization while preserving common business rules. The prototype API additionally supports generic consistency preconditions.” In a real integration, investigate equivalent existing conditional-write features or explicitly state the limitations and adaptations needed. No redesign is required merely to preserve the current MSc comparison; all conditions use the same API capabilities.

Source: [precondition definition](../../../shared/authority_common/preconditions.py), [transaction checks](../../../business-api/business_api/service.py), [adapter headers](../../../business-api/business_api/mcp_adapter.py).

### 2. Current journals are not sufficient independent evaluation traces

**Observed:** `Gateway.invoke` records an arguments hash for each attempt and a response hash for prepared feedback. Raw arguments of reserved writes exist in journal operation payloads, but early denied calls have no corresponding reservation or upstream business execution. There is no implemented model conversation/input trace. API response emission is explicitly not proof of model exposure.

**Implication:** The evaluator cannot reconstruct every denied proposal or the exact filtered response seen by the model from the existing journals alone. A hash verifies a payload if that payload is retained elsewhere; it does not reconstruct the payload.

**Before model runs:** Capture exact sanitized tool names/arguments, tool results as forwarded, model messages after framework transformations, final report, usage, stopping reason, and correlation IDs in the runtime evidence. Keep credentials out. Join these with gateway decisions and actual API effects. This is deferred runtime/evaluation work, not evidence that the gateway's permission checks are misplaced.

Source: [attempt and response logging](../../../gateway/authorization_gateway/engine.py), [journal](../../../gateway/authorization_gateway/journal.py).

### 3. Add explicit cost measurements before the pilot

**Observed:** The gateway journal records wall-clock event timestamps, but the reviewed gateway code has no dedicated monotonic duration measurements separating policy computation, private metadata requests, forwarding, journal work, and total invocation time. Every new write, including C1, currently performs private projection reads and uses the journal.

**Implication:** Current code can support configuration comparisons, but timestamps alone do not establish the planned local checking latency. C1 is a gateway baseline with shared infrastructure overhead, not a raw-API/no-gateway baseline.

**Before the pilot:** Instrument and define local rule-check time, gateway elapsed time including state acquisition, upstream request counts/time, and full agent episode time. Record model calls/tokens separately. If reporting overhead relative to direct API calls, add an explicitly separate engineering measurement; do not silently describe C1 as that control.

Source: [projection and execution](../../../gateway/authorization_gateway/engine.py), [event timestamps](../../../gateway/authorization_gateway/journal.py).

### 4. Verify complete mediation in the eventual agent deployment

**Observed:** Gateway mode is explicit and does not fall back when selected configuration fails. Direct development mode still exists when `GATEWAY_URL` is absent. The manual UI can use the API directly. The repository does not provision an isolation boundary preventing an agent process from reaching the API or trusted files.

**Implication:** Direct development access is not itself a gateway bug. Complete mediation is still an assumption to enforce and test when the AG2 runtime is launched.

**Before model runs:** Make the experiment launcher require gateway configuration, exclude upstream credentials and administrative/filesystem/arbitrary-HTTP tools from the agent's capabilities, and test the actual isolation boundary. Preserve manual development tools outside the experiment. A gateway integration test proves that one path works, not that no other route exists.

Source: [adapter startup](../../../business-api/business_api/mcp_adapter.py), [gateway deployment limits](README.md).

### 5. Freeze the implemented permission semantics explicitly

These choices are documented and coherent, but affect what the experiment will demonstrate:

- `max_quantity` counts units across the entire resulting draft. `requirement_limits` supplies separate optional per-requirement ceilings; it is not an allowlist of requirement IDs.
- Each layer has one `products` set governing catalog visibility, explicit inventory reads, draft-detail disclosure, and draft contents. It cannot currently express “read product P-C but never select P-C for a write” within the same layer. Decide whether this coupling fits the chosen scenarios. If separate product read/write scope is required, change the contract and tests deliberately before freezing it.
- C2/C3 can change the data returned to the model through filtering. The tool catalog remains identical, but effective information is not necessarily identical. Interpret the comparison as the whole configured authorization behavior, not solely an isolated write-blocking rule. Record injection exposure after filtering/context handling.
- Private gateway metadata reads are distinct from content disclosed to the agent. Define this trusted boundary in the scorer; blindly counting every API read as an agent disclosure would misclassify preflight checks.
- Successful creates and positive additions are budgeted; decreases do not refund additions. A product substitution counts its positive addition. These are chosen task-effect semantics, not a universal rule for financial expenditure.

The example context is a development artifact: it allows updates to D-A and up to two creates. It is not the same as the earlier illustrative task allowing only one new draft and no existing-draft changes. Neither is automatically wrong; the final task, intended authority, and supplied policy must agree explicitly.

Source: [policy model](../../../gateway/authorization_gateway/policy.py), [disclosure implementation](../../../gateway/authorization_gateway/engine.py), [example context](../../../gateway/context.example.json).

### 6. Keep the research scope bounded and update current-status documentation

The gateway already has enough mechanisms for the planned study. Multi-task hosting, distributed policy services, OAuth delegation, and production deployment hardening are not required next.

The top-level RSD/DSD now acknowledge implementation, but DSD's component table and section 6 still say “not implemented.” Older walkthrough/diagram descriptions also predate this gateway. Retain historical evidence, but distinguish historical designs from the current implementation when preparing the thesis methods section.

## Recommended next milestone

1. Define one complete case using the current API fixture and policy semantics: task instruction, goal, intended read/write authority, policy inputs, verified legitimate path, and selected prohibited probes.
2. Implement the independent evaluator against known-good and known-bad scripted trajectories. Do not import gateway allow/deny logic as scoring truth. Include a reversed unauthorized mutation and a denied attempt followed by successful work.
3. Add the missing trace and timing capture while connecting one AG2 agent. Keep all three conditions, model-visible instructions and runtime limits matched.
4. Run that case end to end under C1/C2/C3. Only then expand scenario families, sensitivity, impossible-task handling and model coverage according to the agreed design.

This review supports continuing the thesis direction. It does not establish model competence, injection resistance, a frozen evaluation protocol, or company-level deployment readiness.
