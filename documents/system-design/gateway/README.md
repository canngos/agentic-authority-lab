# External authorization gateway

The [development plan](PLAN.md) was written before implementation. The Python package
`gateway/authorization_gateway` now provides a separate HTTP proxy process;
it does not access the business PostgreSQL database. It shares installed dependencies
and the contracts in `shared/authority_common` with the existing adapter. It does
not import business API implementation modules. The UI continues to call the API directly.

See the [thesis-alignment review](THESIS_ALIGNMENT_REVIEW_2026-11-10.md) for the subsequent independent code review, fresh 92-test result, API-extension qualification, and trace/timing/deployment work needed before model evaluation.

## Implemented behavior

| Phase | Implemented |
|---|---|
| 1 | Strict version-1 trusted context; C1 task-type tools, C2 standing intersection, C3 additional task intersection; required policy fails closed |
| 2 | Authenticated private state reads; complete PATCH projection; optional atomic API state/run preconditions; existing business rules unchanged |
| 3 | Separate detail disclosure, filtered collections, write acknowledgments, trusted creation bindings, durable positive-addition/create counters and pending reservations |
| 4 | Gateway HTTP transport, fixed MCP catalog, private binding token, bounded exact transport retries and correlated SQLite events |
| 5 | Scripted policy/API/transport tests and startup documentation; verification results below |

The contract is loaded once by the trusted launcher. Neither HTTP bodies nor MCP
arguments can supply a condition, task identity or permissions. There is one context,
one upstream business principal and one journal per gateway deployment. All eight
tools remain visible even when some are denied.

`read_projects`, `read_orders` and `read_drafts` are explicit detail-resource grants.
`read_orders` also permits listing draft summaries, filtered by draft read scope.
`write_orders` permits creation; `write_drafts` permits updating existing drafts.
Order grants do not implicitly grant draft details or updates. Project grants do not
implicitly grant every order in a project. Cross-order read dependencies can therefore
be expressed independently of writes. `read_created`/`write_created` grant access only
to IDs from successful creates in this journal; listing an ID does not bind it.

Each active restriction layer supplies product IDs, catalog query groups, editable
fields, destinations and complete-draft quantity/value ceilings. Requirement limits
are optional per-requirement ceilings, not a requirement allowlist. Product restrictions
filter catalog results, gate explicit inventory batches all-or-deny and gate draft
contents. Group restrictions govern catalog queries. Fields govern supplied PATCH
fields; product/destination/quantity/value checks cover retained state as well.
Full writer responses additionally need the `drafts.get` tool and resource/product
permissions; otherwise only draft ID, version and status are returned.

C3 also limits successful creates and cumulative positive added units. Additions are
computed by requirement/product pair across complete before/after states, then summed.
Decreases do not refund units; changing to another product counts its positive addition.
Failed operations spend nothing. These are implemented local semantics, not a frozen
experimental protocol or an independent intended-authority oracle.

## Run locally

From the repository root, install the workspace with `.venv/Scripts/python.exe -m pip install -e .`. Start the business API normally.
Copy [context.example.json](../../../gateway/context.example.json) into a private runtime directory and
replace `service_run` with the initialized service episode ID from trusted fixture
setup or the API's CLI evidence export. Adjust the policy explicitly for your task.
The example is development configuration, not an evaluation solution.

In a **gateway-only shell**, set these private environment values:

```powershell
$env:BUSINESS_API_URL = 'http://127.0.0.1:8000'
$env:BUSINESS_MCP_USERNAME = 'agent'
# Set BUSINESS_MCP_PASSWORD through your private launcher/secret handling.
$env:GATEWAY_CONTEXT = 'C:\private\task-context.json'
$env:GATEWAY_JOURNAL = 'C:\private\task-journal.sqlite'
# Set GATEWAY_TOKEN to a randomly generated secret of at least 32 characters.
.venv/Scripts/python.exe -m uvicorn authorization_gateway.app:from_env --factory --host 127.0.0.1 --port 8002 --workers 1
```

The journal directory must already exist and be private. A process-lifetime OS lock
rejects another worker using that journal. Restart with the same context and journal;
changing the context fingerprint fails startup. Archive the journal with its context
after ending a task. Never delete a live journal to clear a limit or pending operation.

In the **MCP adapter's private environment**, provide only `GATEWAY_URL` (for example
`http://127.0.0.1:8002`) and the matching `GATEWAY_TOKEN`, then launch:

```powershell
.venv/Scripts/python.exe -m business_api.mcp_adapter
```

When `GATEWAY_URL` is present, gateway configuration failures never fall back to direct
mode. With it absent, the adapter retains its existing direct API development mode.
The gateway is not enabled in the manual Compose stack. Agent deployments must isolate
the model/runtime from upstream credentials, policy files, journals, shell tools and
direct API network access. This repository does not provision that network sandbox.
Use TLS/authenticated private networking if moving beyond loopback.

## Consistency, retries and evidence

The gateway resolves immutable parents, retained draft fields and current catalog
prices through private account-authenticated API reads. It hashes the complete priced
before/after projection. `X-Business-State` is an optional generic API precondition,
checked after business validation inside the existing locked write transaction.
`X-Service-Run` pins requests to the initialized service run, including replays.
Direct callers omitting these headers retain their existing behavior. The API never
loads a gateway contract or decides C1/C2/C3. API authentication, roles, tenant checks,
stock/compatibility checks, optimistic versions and idempotency remain authoritative.

Each model invocation receives a fresh adapter operation key. A transport retry retains
that exact key and arguments; it never changes expected versions. Before forwarding a
write, the gateway durably reserves its projected effect. An uncertain response leaves
the reservation pending and blocks all new writes. The adapter and upstream client
each permit one transport retry (at most four upstream attempts for one invocation).
An exact retry reconciles the API's idempotent result without spending again. Successful
replays still go through API account checks and gateway disclosure checks. Known
business/schema/version failures close the operation; submit a new key for a new attempt.
Authentication failures and technical uncertainty conservatively retain pending writes.

If retries are exhausted, a trusted operator can inspect the private `operations`
table and resubmit its stored `tool`/`arguments` to `POST /v1/invoke` with the original
key and binding token. Do not manufacture a replacement key to bypass reconciliation.
This is an operator recovery procedure; no model-visible recovery/admin tool exists.

Journal events distinguish attempts, authorization, private state reads, upstream
results, prepared feedback and HTTP status. They link task/condition, operation keys,
gateway request IDs and the actual API-generated request IDs. API exports remain the
source of committed effects. The [tracing implementation](../tracing/README.md) now
retains exact sanitized attempt/response payloads alongside hashes, propagates
OpenTelemetry context and records separate timing spans. Passwords/tokens are not
recorded. HTTP status and scripted receipts are not proof of model observation.
Full model traces, turn IDs and scoring are deferred to runtime integration.

## Verification and limits

Tests run with isolated PostgreSQL schemas. The initial configured local database was
unavailable; verification uses a disposable PostgreSQL instance instead. See the final
verification entry below for completed results.

Verification on 10 November 2026: the full API regression suite passed **85 tests**
in 67.58 seconds. A subsequent gateway/MCP integration run passed **23 tests** in
32.26 seconds, including real stdio MCP → HTTP gateway → HTTP API processes with no
API credentials in the adapter environment. After adding retained-state, field/value/
destination and write-only disclosure cases, the focused gateway suite passed **26
tests** in 24.99 seconds. These are scripted engineering checks, not model experiments.
The tests also cover C1/C2/C3 differences, malformed contracts, run mismatch, atomic
price races, lost committed responses, durable reservations, exact replay, account
revocation, cumulative non-refunding effects and exclusive journal ownership.

```powershell
# Set TEST_DATABASE_URL to a reachable test server first; from the repository root:
.venv/Scripts/python.exe -m pytest -q
```

Supported deployment is one sequential task context per isolated service run. Do not
run other gateways against that run or reset its state during a task. Draft races are
checked atomically; catalog/requirements/inventory are otherwise fixed episode facts.
Journal durability relies on its local filesystem and retaining the file. Trusted
operators can bypass this application boundary and must not be treated as attackers.
Multi-task hosting, dynamic policy revocation, distributed journals, production
deployment hardening, full agent runtime, evaluation/scoring and model experiments
remain proposed work.
