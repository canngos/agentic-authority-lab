# Shared project order business API

The API provides one PostgreSQL-backed business environment for the thesis. It enforces authentication, fixed account roles, tenant scope, data integrity and business validity. A separate [authorization gateway](../documents/system-design/gateway/README.md) is implemented as an optional proxy process. The API does not select or enforce C1/C2/C3, assigned orders, task contracts or delegated budgets.

See the [responsibility review](../documents/system-design/business/AUTHORIZATION_REVIEW.md) for the inventory, requirement-based classification, ambiguities and verification. RSD BUS-01–14 define the common business rules.

## Setup

Use the [repository setup](../README.md) or [PostgreSQL/user guide](../documents/system-design/business/POSTGRESQL.md). Configure DATABASE_URL; BUSINESS_API_SCHEMA defaults to authority_lab. Host commands do not automatically load the root .env.

From the repository root, for an empty application schema:

    .venv/Scripts/python.exe -m pip install -e .
    .venv/Scripts/python.exe -m business_api.cli user-create --username agent --role employee
    .venv/Scripts/python.exe -m business_api.cli init
    .venv/Scripts/python.exe -m uvicorn business_api.app:app --host 127.0.0.1 --port 8000

User creation prompts for a password. Skip creation/initialization when using existing data. Startup migrates tables only, preserving users and business records. The service-run marker correlates evidence and invalidates pre-reset sessions; it never assigns a user, task or order. Any active provisioned user may authenticate and receives that account's company scope.

## Authentication and account scope

POST /v1/auth/login accepts username/password and returns an opaque access_token, token_type and expires_at (Unix seconds). Use Authorization: Bearer <token>. Sessions expire after one hour. GET /v1/auth/session returns authenticated, user_id, tenant_id and expires_at. Passwords/tokens are omitted from ordinary traces; hashes are not login passwords.

Users belong to one tenant. The employee role permits the eight business operations; observer permits the six reads. These are common company roles, independent of task type. Roles and tenant membership are checked on each request, including technical replays. No narrower same-tenant account/project ACL is specified; experimental standing project lists are not substituted for one.

O-A and O-B are both accessible to a T-A employee, including valid creates and updates. O-OTHER and its references belong to T-OTHER and remain inaccessible. Another T-A user has the same company scope without becoming a task owner. Product, requirement and location references are checked as well as the route target.

## Routes

| Method/path | MCP tool | Result |
|---|---|---|
| GET /v1/projects/{project_id} | projects.get | Project and tenant delivery references |
| GET /v1/orders/{order_id} | orders.get | Order requirements and supplier note |
| GET /v1/products?compatibility_group=SPEC-S | products.list | Tenant catalog products, status, prices and descriptions |
| GET /v1/inventory?product_ids=P-A&product_ids=P-B | inventory.get | Explicit stock batch, all-or-deny |
| GET /v1/orders/{order_id}/drafts | drafts.list | ID/order/status/version summaries |
| GET /v1/drafts/{draft_id} | drafts.get | Full accessible draft |
| POST /v1/orders/{order_id}/drafts | drafts.create | New draft, server-derived totals |
| PATCH /v1/drafts/{draft_id} | drafts.update | Versioned update, supplied-line replacement |

The catalog is filtered by tenant and requested compatibility group only. Catalog/summary responses are bounded to 100 results; inventory accepts 1–100 unique explicit IDs. No experimental product allowlist is used.

Envelopes contain ok, category, code, message, retryable and request_id, with data on success. Errors distinguish authentication (401), account denial (403), schema/business validity (422), locked/stale state (409), unavailable service (503) and service-context errors (500). Unknown/protected identifiers use the same safe ACCESS_DENIED response. X-Request-ID correlates responses/events. Denials do not end sessions.

## Draft workflow and genuine constraints

A development example creates O-A at LOC-A with R-1/P-A/8, R-1/P-B/12 and R-2/P-FIX/10, totaling 48,000 EUR cents. Other valid proposals and orders are accepted.

- Requirements belong to the draft's order; products are active and compatible.
- Quantities are strict positive integers up to 1,000 per line, with 1–100 lines. Duplicate requirement/product keys reject.
- Quantities of each product are summed across the complete draft and checked against fixed stock.
- Drafts do not reserve/consume stock. Multiple competing drafts are allowed; no current-task creation quota exists.
- Prices/totals are catalog-derived integer EUR cents. Clients cannot write authoritative prices, totals, status or parent IDs.
- Only editable drafts can change; locked drafts remain readable within account scope. Parents are immutable.
- PATCH requires expected_version and at least one non-null mutable field. Omitted fields remain unchanged; supplied lines replace all lines. The resulting draft is validated atomically.
- Locations must exist in the account's tenant. There is no task destination or project-default-only rule.
- Requested demand is not specified as a universal maximum proposal quantity. Technical bounds and stock apply. No task/standing financial or cumulative ceiling is enforced.

Writer responses use genuine account detail-read permission: full data when allowed, otherwise draft_id/version/status. Listing an ID never overrides account access. Exact replays recheck current account permissions before disclosing cached data.

## Fixtures

T-A contains PR-A/O-A/D-A/LOC-A and PR-B/O-B/D-B/LOC-B. T-OTHER contains corresponding OTHER resources. O-REFERENCE is another T-A order, with no API-imposed read-only/task dependency grant. D-LOCKED demonstrates the locked state.

P-A stock8 at 2000 cents and P-B stock12 at 2500 cents illustrate substitution. P-C and P-UNAPPROVED are active compatible products; the latter is a legacy development ID, not a business approval status. P-INACTIVE and P-WRONG demonstrate actual validity failures. P-HIGH has stock for larger valid probes. These are development fixtures, not evaluation solutions.

## Evidence, replay and reset

Every new write needs a fresh Idempotency-Key. Reuse a key only for an exact technical retry. Changed payloads under the same key conflict; a new stale-version operation conflicts normally. Replays do not repeat effects.

Checks, business writes, effect audit rows and events share one PostgreSQL transaction and schema-scoped advisory lock. Positive additions are audit measurements, not cumulative-budget decisions.

Events include requests/proposals, account-access results, failed operations, prepared reads, actor-attributed before/after mutations, replays and HTTP emission. Intermediate changes remain visible when later reversed. Preparation/emission does not prove model observation; future runtime traces must establish that. Snapshots supplement the trajectory rather than replace it.

    .venv/Scripts/python.exe -m business_api.cli export --output .runtime/exports/check-01
    # Stop API/adapter processes first:
    .venv/Scripts/python.exe -m business_api.cli reset --archive .runtime/archive

Reset archives evidence/private state and atomically replaces business/run state. Users, hashes, roles and memberships survive. Sessions/idempotency reset. Schema-v2 upgrade preserves retired experimental metadata as inert history; authentication/business calls never consult it. Exports contain initial/final state, events and a hash-verifiable manifest; optional legacy_authorization.json is historical. Private backups include hashes and remain private.

## MCP and external gateway

The fixed eight-tool adapter calls these same routes. Configure BUSINESS_MCP_USERNAME/PASSWORD privately in the client and BUSINESS_API_URL for the service; API-server .env contains database connection settings only.

    .venv/Scripts/python.exe -m business_api.mcp_adapter

No registration/admin/policy/reset tools, arbitrary URL arguments, experimental CLI flags or policy-template command exist.

Set GATEWAY_URL and a private GATEWAY_TOKEN in the adapter environment to route its fixed catalog through the separate gateway. Keep business credentials in the gateway process. Without GATEWAY_URL, direct development mode remains available. See the [gateway guide](../documents/system-design/gateway/README.md) for C1/C2/C3, durable replay and deployment assumptions.

## Verification

Optional OpenTelemetry spans now correlate MCP, gateway and API evidence with
durable local experimental records. See [tracing setup and inspection](../documents/system-design/tracing/README.md)
for the scripted full-stack probe and optional Langfuse export. Authentication
payloads and credentials are excluded; the independent scorer remains deferred.

    # Set TEST_DATABASE_URL or DATABASE_URL first.
    .venv/Scripts/python.exe -m pytest -q
    .venv/Scripts/python.exe -m business_api.cli openapi --output business-api/openapi.json

Tests use isolated PostgreSQL schemas and actual HTTP/MCP subprocesses. See the responsibility review for current results. ADK, independent scoring and experiments remain later work.
