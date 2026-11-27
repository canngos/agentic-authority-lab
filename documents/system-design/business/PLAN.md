# Business API implementation plan

**Version:** 0.4
**Date:** 10 November 2026
**Status:** API responsibility correction verified by 51 PostgreSQL tests; gateway deferred.

This revision supersedes the earlier plan's API-embedded experimental enforcement. See [AUTHORIZATION_REVIEW.md](AUTHORIZATION_REVIEW.md) for classification. The gateway has not been implemented and is outside this phase.

## Business environment phases

| Phase | Deliverable | Completion checks |
|---|---|---|
| 0 — Contract | Account boundaries/business rules separated from task delegation | BUS-01–14 classifications and ambiguities documented |
| 1 — Persistence | PostgreSQL, shared fixtures, trusted administration | Same T-A account accesses O-A/O-B; O-OTHER inaccessible; migration preserves records |
| 2 — Account access | Stored users, opaque sessions, fixed roles/tenant checks | Multiple users can sign in; no assignment binding; account checks cover replay |
| 3 — Reads | Project/order/catalog/inventory/draft routes | Tenant filtering, bounded results, all-or-deny batches, read evidence |
| 4 — Writes | Atomic proposals, compatibility/stock, totals, state/versions | Valid operations on either accessible order; invalid changes have no partial effects |
| 5 — Observation | Actors/requests, prepared results, before/after effects, failures/replay/export | Reversed changes remain visible; snapshots alone insufficient |
| 6 — MCP/UI | Fixed tools/manual UI over the same API | Real HTTP/MCP behavior; no experimental policy switches |
| 7 — Readiness | Focused regressions/deployment checks | Actual results recorded; temporary helpers/artifacts cleaned |

## Preserved constraints

Positive strict quantities and the common 1000-unit line bound, input/result sizes, active compatible products, own-order requirements, per-draft stock, immutable parents/status/prices, locked state, server totals, versions and idempotency remain genuine API constraints. Inventory is read-only; competing proposals do not reserve it.

Specified account scope is tenant-wide resource access plus fixed roles. No narrower project ACL is inferred from an experimental standing list. Project-only delivery and demand-as-an-absolute-proposal-cap are not specified; revisit them explicitly if the workflow changes.

## Deferred gateway phase

The future external gateway will implement C1 task-type tool names, C2 standing arguments and C3 trusted task records/fields/values/stateful effects. It owns condition selection, policy validation and task-specific feedback. This correction does not implement that component.

ADK, experiment budgets, model-input/exposure tracing, independent scoring, held-out cases and statistical collection remain later work. The RSD/DSD cover the overall planned system; this API implements only account access and business behavior.
