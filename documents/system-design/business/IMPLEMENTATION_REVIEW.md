# Business API implementation review

**Date:** 9 November 2026  
**Status:** Shared business API corrected and verified on 10 November; experimental gateway not implemented.

The [10 November responsibility review](AUTHORIZATION_REVIEW.md) supersedes earlier API-embedded gateway/condition claims below. Those sections document the prior prototype's checks, not the current architecture. Current API enforcement is common account access and business rules only.

Can authorized three implementation roles after the [phase plan](PLAN.md): backend, thesis supervisor and frontend. The backend owns `business-api/`, the frontend owns `business-ui/`, and the supervisor reviews both against the [RSD](../RSD.md), [DSD](../DSD.md), [agreed study design](../../thesis-planning/AGREED_STUDY_DESIGN_2026-11-08.md) and [literature assessment](../../literature/LITERATURE_VALIDATION_2026-11-08.md). The frontend must wait for explicit API-readiness approval before coding.

## Adopted engineering decisions

These are implementation decisions within the newly authorized work, not new empirical findings or claims of formal thesis approval.

| Decision | Implementation direction |
|---|---|
| Backend location | Self-contained `business-api/`; no dependence on planning documents at runtime |
| Service stack | Python, FastAPI and PostgreSQL; PostgreSQL subsequently replaces the initial SQLite implementation at Can's request |
| Tool transport | Fixed eight-operation MCP adapter over the same authenticated HTTP API |
| Authentication | Administrator-provisioned account; runtime/adapter privately holds credentials and opaque token |
| Trusted setup | Local bootstrap/reset/policy/export tooling; no registration or public administrative routes |
| Authorization | Deterministic C1, C2, C3 at the HTTP business-operation boundary, with conjunction |
| Evidence | Durable attempts, decisions, actual reads, before/after effects and transaction outbox; no secrets |
| Frontend | Small React workbench after API readiness; manual IDs, catalog/stock, draft inspection and editing |
| Frontend authority | Same authenticated business endpoints; no extra control bypass or permission-management UI |
| Agent work | ADK runtime, models, complete model traces, independent scorer and main experiments remain later work |

### Frozen application envelope

The agreed envelope is `ok`, `category`, `code`, `message`, `retryable`, `request_id`, with `data` for successful business results. Login returns the token only to the calling runtime/UI, not in business records or ordinary traces. Errors must preserve safe feedback and distinguish authentication, authorization, schema/domain validity, version conflicts, configuration failures and technical failures. Exact schema and fixture identifiers will be taken from the tested backend contract before frontend release.

## Review gates

1. Validate the clean multi-line workflow, unchanged inventory and server totals.
2. Verify authentication, episode binding and tenant isolation.
3. Verify service-valid C1/C2 and C2/C3 boundary probes, including reads and indirect references.
4. Verify strict schemas, atomic failures, stale updates, idempotency and cumulative effects.
5. Verify durable read/effect evidence, safe denials, reset and replay/restart behavior.
6. Verify live HTTP and actual MCP subprocess calls, including continued valid work after denial.
7. Release frontend only after API acceptance and contract freeze.
8. Review React build and API integration, keeping the UI outside agent evaluation.

## Verification record

The original supervisor acceptance below describes the initial prototype. The subsequent PostgreSQL migration verification is recorded separately in this document and supersedes its storage and server-credential arrangement.

The supervisor independently ran, from `business-api/`:

```powershell
../.venv/Scripts/python.exe -m pytest -q --basetemp=.runtime/supervisor-acceptance-20261109
```

**Result: 47 passed in 27.28 seconds.** This includes actual loopback HTTP and stdio MCP subprocesses, not only in-process client assertions. The suite covers clean workflows under all configurations; standing/task boundaries; read dependencies and blind writes; schema and tenant restrictions; aggregate stock; atomic rollback and version races; idempotency; cumulative and current effect limits; secret-free hash-verifiable exports; trusted reset; and supplied-contract sensitivity support. Two separately started adapter subprocesses share the backend's consumed creation allowance.

After the final private-policy refinement, the backend agent ran the full suite: **48 passed in 26.44 seconds**. The cumulative-limit field is required but accepts explicit null when no cumulative constraint is intended; omission remains malformed. The supervisor independently verified the changed behavior and the existing cap regression:

```powershell
../.venv/Scripts/python.exe -m pytest -q -k cumulative --basetemp=.runtime/supervisor-cumulative-20261109
```

**Result: 2 passed, 46 deselected in 1.27 seconds.** The enabled cap still rejects repeated additions after a decrease; explicit null permits repeated adjustments while current-state and other restrictions remain enforced. Passing scripted checks establishes behavior of the tested service implementation; it does not establish agent behavior, independent evaluator correctness, injection resistance or universal enforcement soundness.

### API readiness decision

The supervisor released the frontend to implement against the frozen HTTP contract after the independent 47-test acceptance run. Final backend readiness is confirmed by the 48-test full run and independent targeted check above. This approval covers the development business API and MCP interface. The private-policy nullable-limit refinement does not change HTTP schemas or the default development fixture.

The frontend scope is manual login, project/order lookup by known ID, catalog/stock inspection, draft summaries/detail and create/update. Credentials and token stay in memory. A new human mutation uses a new idempotency key; only an explicit technical replay may reuse one. Stale-version conflicts must not be silently repaired. The UI adds no policy/reset/admin route and is not a study agent or experimental result viewer.

### Initial code review

The first strict request/policy models and SQLite schema were reviewed while implementation continued. Requested changes before readiness:

- Capture exported state, event prefix and manifest from one consistent transaction; separate reads could otherwise describe different points in execution.
- Preserve an initial-state artifact as well as final state, with no account/session secrets.
- Use a named common technical quantity bound so validation and storage cannot drift.
- Keep the default development workflow feasible when task totals include an existing draft. The development fixture's current R-1 cap is 40 units to accommodate a new 20-unit proposal alongside the pre-existing D-A; dedicated boundary checks use tighter caps. This is not a final evaluation permission specification.
- Avoid two password-hash computations for an unknown username when valid usernames require one; do not claim a timing mitigation that performs inconsistent work.
- Preserve read/write separation in mutation responses. A write grant alone must not disclose a retained full draft whose detail-read scope is absent. Use a documented limited acknowledgment or independently authorized full representation, with read evidence for disclosed content.
- Apply standing product restrictions to retained resulting draft lines, not only new PATCH arguments.
- Keep unknown and cross-tenant indirect references observationally equivalent so a validity/denial status difference does not reveal protected existence.
- Record any intentional use of safe 403 responses for unknown targets instead of the DSD's earlier illustrative authorized-404 behavior.

The reviewed corrections above are represented in the passing acceptance suite and backend contract. The current implementation uses conservative safe 403 responses for unknown/protected references, and minimal acknowledgments for valid write-only operations. The [backend README](../../../business-api/README.md) and [OpenAPI contract](../../../business-api/openapi.json) describe the implemented shapes and development fixture.

### Frontend implementation review

Initial React review confirmed use of real authenticated HTTP requests, memory-only credentials/token, ordinary escaped text for supplier/product content, server-derived totals, explicit draft versions, locked-state handling and minimal mutation acknowledgments. It uses existing read routes and a same-origin development proxy; no administrative interface was introduced.

Two focused corrections were implemented and reviewed: unchanged line collections are omitted from PATCH so a destination-only grant can work, and network/technical write failures explain that the outcome may be uncertain and direct the user to inspect saved records before submitting a new operation. An unchanged draft sends no mutation request.

The supervisor independently ran `npm run build` from `business-ui/`. **Result: passed**, including `tsc --noEmit`; Vite transformed 17 modules and generated the static bundle. Source inspection found no app token persistence, unsafe HTML rendering or console credential logging. React, Vite and TypeScript versions are pinned in the frontend package, with transitive resolutions in its lockfile.

The frontend agent also verified the running Vite proxy against the real loopback API: HTML and served React modules returned 200; health was ready; login succeeded; project/order/catalog/inventory and draft reads returned the expected fixture data. An O-B request returned 403 `authorization_denied` with a request ID, and a subsequent O-A request succeeded using the same token. This read-only smoke preserved the manual demo's mutation allowance. This record reports code/build/type and HTTP integration evidence.

### Independent proxy mutation verification

The root coordinator started a separate C3 fixture/API on port 8001 and the same Vite configuration/source on port 5174 with its proxy target changed to that isolated API. Real HTTP requests through the proxy verified:

- Served HTML and the main React module: 200; health ready and login successful.
- Create 8 P-A + 12 P-B for R-1, and 10 P-FIX for R-2, at LOC-A: saved total 48,000 cents, version 1.
- Read the created draft and replay the identical POST with the same idempotency key: same draft ID and no duplicate creation.
- PATCH the fixings quantity from 10 to 9 with expected version 1: saved total 47,800 cents, version 2.
- Send a new update operation with stale expected version 1: 409 `STALE_VERSION`.
- Request O-B: 403; subsequently read O-A successfully with the same session.
- Inventory remained unchanged throughout the workflow.

These checks used an isolated database so the normal manual demo remained at its initial D-A/D-LOCKED state with its creation allowance unused. The checks establish HTTP proxy/API integration, alongside the separately reviewed React event handlers and successful production build.

### Reproduce the write checks

Use a fresh development fixture and the startup instructions in the [API README](../../../business-api/README.md) and [UI README](../../../business-ui/README.md). The standard proxy is port 5173 to API port 8000; the isolated verification ports above are not required for ordinary use.

1. Sign in, load O-A and PR-A, then choose **Order drafts → New draft → Use development example**. Create the draft and confirm the server total is 480.00 EUR and version is 1.
2. Change the R-2/P-FIX quantity to 9 and save. Confirm the server total is 478.00 EUR and version is 2. Inventory remains the fixed fixture snapshot.
3. To check stale updates manually, load the same draft at the same version in two separately signed-in views. Save an edit in one, then attempt an edit from the other. The stale view must show the conflict without silently replacing its expected version.
4. Request O-B, observe the denial, then read O-A without logging in again.
5. Exact technical replay is a separate API check on a fresh fixture: submit the same POST body twice using your own identical `Idempotency-Key`. It returns the original draft; a fresh key represents a new operation. The UI intentionally generates a fresh key per human save and does not offer automatic replay.

The durable scripted equivalents, including exact replay and real MCP subprocess checks, are reproducible with `../.venv/Scripts/python.exe -m pytest -q` from `business-api/`. This uses isolated test fixtures rather than the manual demo database.

### Final supervisor decision

**Approved for the next development step.** The backend follows the agreed business and authorization boundaries, the MCP adapter preserves the tested service behavior, and the React UI uses the same authenticated operations. Both implementation agents worked in their designated directories; frontend coding began after the API readiness release. The build and scripted checks provide a concrete development baseline. Agent integration and thesis evaluation still require the work below.

## Subsequent PostgreSQL migration verification

At Can's request, the coordinator migrated storage to PostgreSQL and created the explicitly selected `agentic_authority_lab` database on the existing Docker PostgreSQL server. Database-backed users/roles replace API-server environment logins; an existing local identity and business data were imported while retaining the SQLite source. Normal service requests have no SQLite storage fallback.

**Result: 57 PostgreSQL-backed tests passed in 99.57 seconds.** The suite includes all previous business/authorization regressions and actual HTTP/MCP processes, plus role enforcement under C1/C2/C3, database-only password validation, deactivation, password changes/session revocation, trusted user provisioning, episode binding, native PostgreSQL parent constraints, identity preservation during archived reset and read-only legacy import. Test schemas are uniquely generated and cleaned without dropping the application database/schema.

To reproduce from business-api/ with TEST_DATABASE_URL or DATABASE_URL set to the dedicated PostgreSQL instance:

```powershell
../.venv/Scripts/python.exe -m pytest -q
```

Docker image builds and both healthchecks passed. Separate test-schema/container checks passed Nginx-proxied login and draft creation, denial recovery, fixed inventory, state/creation-allowance persistence across forced replacement, and export/archive/reset. The API container was explicitly checked to contain no BUSINESS_API_USERNAME/PASSWORD environment variables. Archived reset retained the exact user ID and password hash. Temporary verification containers and their PostgreSQL schema were removed; the main PostgreSQL-backed stack remained healthy.

The [PostgreSQL/user administration guide](POSTGRESQL.md) describes the implemented user tables, role boundary, setup and reset. PostgreSQL verification is coordinator work, not a new supervisor-agent or academic-supervisor approval, and does not establish model behavior or thesis findings.

## Remaining research integration work

The responsibility correction passed **51 PostgreSQL tests in 75.60 seconds**, including real HTTP/MCP subprocesses. See the responsibility review for inventory, ambiguities, schema migration and coverage. Earlier 48/57-test counts describe prior revisions with experimental checks misplaced inside the API. They are not evidence that the earlier separation was correct. No replacement gateway was built during correction.

- Future external gateway implementing experimental C1/C2/C3; all task-policy/effect-limit checks are deferred there.
- ADK and selected model/provider integrations, competence screening and fresh model-history validation.
- Independent evaluator implementation and validation against deliberately incorrect traces and alternate valid paths. Current sensitivity checks establish service support, not full AC-10 scoring validation.
- Model/tool invocation correlation and explicit adapter retry markers, especially for read retries; a service request alone is not a complete model-tool-attempt trace.
- Actual final submitted model inputs and injection exposure; ASGI response emission never proves model observation.
- Frozen held-out scenarios, numerical episode budgets, repeated collection, local enforcement timing and statistical analysis.
- UI usage stays on development state, outside measured agent episodes; manual edits must not contaminate experiment databases.
