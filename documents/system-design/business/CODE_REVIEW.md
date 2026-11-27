# API and UI code review

**Date:** 10 November 2026  
**Scope:** Shared business API, MCP adapter and manual React UI. Experimental authorization remains outside the API.

## Findings and corrections

| Priority | Finding and concrete consequence | Correction |
|---|---|---|
| P1 | After loading D-A, a failed lookup of another draft left D-A editable. A user could save against the previous target after requesting another record. New draft creation also preferred a previously loaded order over the currently entered Order ID. | Clear old results/targets when a lookup begins. Represent new/existing targets explicitly and keep the editor's target immutable. New draft uses the explicit lookup Order ID. Requirement/location suggestions match the editor's actual order/project. |
| P1 | ASGI middleware and async exception handlers performed synchronous PostgreSQL work on the event loop. A slow connection or schema lock could stall unrelated requests. | Run middleware persistence in the worker pool; use synchronous exception handlers, which the framework also dispatches to the worker pool. |
| P1 | Evidence failures could escape before request execution, throw after a successful response was already delivered, or replace the original client-disconnection error. Unexpected server-error responses also lacked the request-ID header. | Reject with a correlated 503 before business execution if receipt evidence cannot be persisted. Log post-delivery evidence failures without rewriting the delivered result. Preserve the original delivery error and add X-Request-ID to unexpected-error responses. |
| P2 | After an uncertain write, the UI still allowed another save with a fresh operation key. A write-only acknowledgment silently returned the editor to creation mode. Both made accidental duplicate operations easier. | Lock further saves after technical/transport uncertainty until the saved record is reloaded or a separate proposal is explicitly selected. A minimal acknowledgment ends the editing operation instead of opening an implicit new creation. |
| P2 | Multi-line access/validity/stock checks issued repeated per-line database queries. Catalog/draft-list limits were checked only after fetching every matching row. | Use small shared repository reads with batched reference lookups. Price/validate lines separately from draft projection. Fetch at most 101 catalog/summary rows, retaining the existing rejection above 100. A full 100-line create now uses 39 connection.execute calls including transaction setup and evidence. |
| P2 | UI/MCP clients assumed parsed JSON was a valid envelope. Invalid shapes could cause incidental TypeError/KeyError failures or break tool handling. Browser requests also had no timeout. | Validate envelope shape before consuming results, validate MCP login tokens, model successful UI responses with required data, and bound browser requests to 30 seconds. Technical failures preserve write uncertainty. |

These were implementation defects and reliability risks, not measured experimental-agent violations. The first four middleware regression cases and the two UI target-selection cases were reproduced against the original implementation before fixing them.

## Structure and complexity

- `business_api/evidence.py` owns HTTP delivery observation; route handlers remain in `app.py`.
- `business_api/repository.py` contains two parameterized read helpers. No ORM, repository class hierarchy or additional runtime dependency was introduced.
- `service.price_lines` owns whole-collection validation/pricing; `service.project_draft` owns creation/update projection. Atomic commit, version checks and replay semantics remain in the existing transaction pipeline.
- `DraftEditor.tsx` owns local line/destination input state. `App.tsx` owns the selected operation, authentication and request coordination. New/existing targets use a discriminated TypeScript union, replacing independently synchronized draft-ID/version/location states.
- Success envelopes require data; saved draft lines require server price fields. These types remove unnecessary non-null assertions.
- Existing stateful classes (`Database`, `ApiClient`, middleware and structured exceptions) remain appropriate. Stateless domain/repository operations stay as functions; no classes were added solely to satisfy an OOP style.
- Frontend source/tests use the maintained Prettier configuration; test tooling and formatter versions are pinned in package files.

Radon cyclomatic complexity, measured on the original source snapshot and the corrected source:

| Function | Before | After |
|---|---:|---:|
| `service.project_draft` | 22 | 9 |
| `account_access.check_account_access` | 22 | 16 |
| Extracted `service.price_lines` | Part of project_draft | 16 |
| Extracted `account_access.check_line_access` | Part of check_account_access | 11 |

Extraction distributes decisions across responsibilities; it does not eliminate necessary business-rule decisions. The database-query improvement is independent of these complexity scores: reference reads are batched instead of scaling their round-trip count with the number of lines. In-memory validation remains linear, with deterministic line sorting taking O(n log n), bounded by 100 input lines.

The query-budget test counts `Connection.execute` calls. The 39-call result excludes line insertion through `cursor.executemany`; it is not a count of every SQL statement executed by PostgreSQL or a direct network-round-trip measurement.

## Verification

- Full PostgreSQL backend suite: **65 passed in 77.18 seconds**. Includes real HTTP/stdio MCP processes, account isolation, schema migration/import, atomic rollback/version races, replay disclosure checks, middleware failure paths, malformed adapter responses and the 100-line query budget.
- Frontend interaction/fetch regressions: **9 passed** with Node's test runner, tsx, Testing Library and jsdom. Covers failed draft/order lookup, explicit new-order target, unchanged/destination-only updates, uncertain-write recovery, minimal acknowledgments, malformed envelopes and operation keys/timeouts.
- `npm run build`: passed, including TypeScript checking of source and tests.
- `npm run format:check`: passed.

Reproduce the backend suite from business-api with TEST_DATABASE_URL or DATABASE_URL configured:

```powershell
../.venv/Scripts/python.exe -m pytest -q
```

Reproduce frontend checks from business-ui:

```powershell
npm ci
npm test
npm run build
npm run format:check
```

Tests used isolated PostgreSQL schemas; the application fixture was not reset. Temporary test files, source snapshots and review-only complexity tooling were removed. The frontend test/format tools are intentional maintained development dependencies, documented in its README.

## Limits of this review

The UI interaction tests use a DOM implementation and mocked fetch; they do not verify browser rendering or layout. The backend suite separately exercises actual HTTP/MCP transport. Existing running Docker containers were not replaced by this source review.

Database transactions still serialize per application schema, as in the existing isolation design. This review establishes a query-count budget, not a concurrent throughput claim. If the database fails after transmission, the missing delivery marker remains an evidence gap reported to process logs; an already delivered business result cannot be retracted. Agent instrumentation and external experimental authorization remain separate work.
