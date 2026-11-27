# Environment readiness

This is the running record for [PLAN.md](../../PLAN.md). Each phase appends its section here. The stack decisions and the evidence behind them are in [Evaluation environment tooling](../deep-research-2026-11/Evaluation%20environment%20tooling.md).

## Baseline 2026-11-27

This is the current code before any rework, still on PostgreSQL.

| Item | Value |
|---|---|
| Python | 3.13.15 (`.venv`) |
| Key packages | fastapi 0.162.2, pydantic 2.14.3, mcp 2.3.0, psycopg 3.3.8, pytest 9.2.0 |
| PostgreSQL | 18.1 (Docker container `some-postgres`, port 5432) |
| Node / npm | v25.2.1 / 11.6.2 |
| Git | `master` at `190da1f` |

### Backend tests

The command was `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`, run with these environment variables:
- `TEST_DATABASE_URL`: taken from `DATABASE_URL` in `.env` (not printed). Each test used an isolated `test_<uuid>` schema.
- `PYTHONUTF8=1`.

| Run | Result |
|---|---|
| Baseline | **102 passed**, 0 failed, 0 skipped, 1 warning, 146.99 s |
| After deleting `main.py` | **102 passed**, 0 failed, 0 skipped, 1 warning, 143.42 s |

The single warning is `PytestConfigWarning: Unknown config option: cache_dir`. It appears only because `-p no:cacheprovider` disables the plugin that reads `cache_dir` from `pytest.ini`. The code itself raises no warnings.

### UI

| Command | Result |
|---|---|
| `npm --prefix business-ui run typecheck` | pass (exit 0) |
| `npm --prefix business-ui test` | **9 passed**, 0 failed |
| `npm --prefix business-ui run build` | pass (exit 0, Vite build in 142 ms) |

### Cleanup

`main.py` (the unused PyCharm sample script) was deleted. The test counts were unchanged.

## Rework map

Verdicts follow PLAN.md's Rework mandate and the stack decided on 27 November: SQLite per episode, OpenTelemetry with self-hosted Langfuse, a frozen UI, and Cedar for verification only. "Task" names the PLAN.md task that carries out the verdict.

### Business API (`business-api/`)

| Module | Current responsibility | Target role | Verdict | Task |
|---|---|---|---|---|
| `business_api/__init__.py` | Package marker | Business API | keep | – |
| `business_api/app.py` | FastAPI routes for 8 operations, login, session and health. Error handlers. `/health` checks for an initialized episode | 10 operations plus login/health | rework: add quotes and submit routes; open the database from `BUSINESS_DB_PATH`; import telemetry from `shared/` | 1.2, 2.1, 2.2 |
| `business_api/service.py` | Operation pipeline: auth, account check, idempotency, read and write projection, pricing, effects, events | Business validity, idempotent writes, effects log | rework: SQL placeholders for SQLite; effects rows gain `idempotency_key`, `tool`, `resource_id`, `before_json` and `after_json`; read operation for quotes; submit transition; stable codes from `ErrorCode` | 1.2, 2.1, 2.2 |
| `business_api/database.py` | PostgreSQL schema v3, `search_path`, advisory lock, schema-v2 migration, seeding of tenants and roles, `export`, `private_backup`, `snapshot`, `event` | Fresh database per episode | **rewrite** for SQLite: the schema without the plpgsql trigger (use an SQLite trigger or drop it); `build_seed`/`copy_for_episode`. Remove the migration path, the advisory lock, `search_path`, `export` and `private_backup` (the runner's bundle owns export). Tenants and roles come from the fixture, not code | 1.1, 1.2 |
| `business_api/repository.py` | `one`/`by_ids` helpers using `psycopg.sql` and `= ANY(%s)` | Business API | rewrite: `?` placeholders, with `IN (...)` for `by_ids` | 1.2 |
| `business_api/fixtures.py` | Hardcoded `dev-order-v3` seed and the `supplier_note` override | Fixture files only | rewrite: seed from a `Fixture` model; the data moves to `scenarios/fixtures/dev-order-v3.json` | 1.1 |
| `business_api/auth.py` | PBKDF2 passwords, opaque sessions, login, authentication, `ApiError` | Authentication | rework: SQLite placeholders. `ApiError` codes come from `ErrorCode` | 1.2 |
| `business_api/account_access.py` | Tenant-scope checks per operation | Tenant scope | rework: add quotes (scoped like `orders.get`) and submit (scoped like `drafts.update`) | 2.1, 2.2 |
| `business_api/users.py` | Trusted user create, list and password change | Authentication (runner-provisioned user) | rework: SQLite; add per-episode user provisioning (see gap G1) | 1.2 |
| `business_api/evidence.py` | ASGI middleware that records request and response events in the API `events` table | API evidence of reads returned to the agent (scorer: executed read violations, T11) | keep; check that it still works on SQLite | 1.2 |
| `business_api/legacy.py` | One-time import from the SQLite v1 database into PostgreSQL | none | **remove** | 1.2 |
| `business_api/cli.py` | Trusted admin commands: migrate, users, user-create, user-password, init, reset, export, import-sqlite, openapi | Seed building and OpenAPI export | rework: keep `build-seed --fixture` and `openapi`. Remove migrate, reset, export, import-sqlite and the user administration commands (the runner provisions episode users) | 1.2 |
| `business_api/mcp_adapter.py` | Low-level MCP `Server` with the fixed catalogue; gateway mode if `GATEWAY_URL` is set, otherwise a direct client | Thin MCP→HTTP translation; gateway-only in experiment mode | rework: `EXPERIMENT_MODE=1` refuses to start without `GATEWAY_URL`; telemetry import from `shared/`. The direct mode stays available for development only | 4.3 |
| `docker-entrypoint.py` | Container start-up runs `Database().migrate()` | none (see gap G2) | remove, or rework to build the seed, depending on G2 | 1.2 |
| `Dockerfile` | API image built with PostgreSQL environment variables | none (see gap G2) | remove, or rework, depending on G2 | 1.2 |
| `openapi.json` | Generated OpenAPI snapshot | Documentation | rework: regenerate after quotes and submit | 2.2 |
| `README.md` | PostgreSQL setup and administration | Business API docs | rewrite for SQLite and the runner | 1.2 |

### Shared (`shared/authority_common/`)

| Module | Current responsibility | Target role | Verdict | Task |
|---|---|---|---|---|
| `__init__.py` | Package marker | Shared | keep | – |
| `models.py` | Pydantic request models; the `OPERATIONS` tuple; `COMMON_MAX_QUANTITY` | Single source of operation models and error codes | rework: add the `ErrorCode` enum and `SubmitInput`. Derive `OPERATIONS` from `TOOLS` instead of keeping a second list | 1.2, 2.2 |
| `tools.py` | Tool catalogue: name → (input model, description) | Single tool catalogue | rework: add `quotes.list` and `drafts.submit` | 2.1, 2.2 |
| `client.py` | Authenticated HTTP client that maps tools to routes; used by the gateway and the direct adapter | Single tool→HTTP mapping | rework: routes for the new tools; telemetry import from `shared/` | 2.1, 2.2, 4.4 |
| `effects.py` | `positive_additions` arithmetic | Shared helper (gateway allowance and scorer) | keep | – |
| `preconditions.py` | `projection_digest` for optimistic write preconditions | Shared helper | keep | – |
| `serialization.py` | Canonical JSON, digest, UTC time | Shared serialization | keep; the canonical digest is extended for the cross-engine snapshot comparison | 1.1 |
| *(new)* `telemetry.py` | – | OpenTelemetry helpers for every process | moved here from `recording/` | 4.4 |
| `README.md` | Package docs | Shared | update | 1.2, 4.4 |

### Gateway (`gateway/`)

The package already has the target split into `policy`, `engine`, `journal` and `app`.

| Module | Current responsibility | Target role | Verdict | Task |
|---|---|---|---|---|
| `authorization_gateway/__init__.py` | Package marker | Gateway | keep | – |
| `authorization_gateway/policy.py` | Contract v1 (`Restrictions`, `Context`), `require`, `resource_allowed`, `check_write` | Pure decision function over contract v2 | rework: contract v2 (read/write product split, quotes, submit); a pure `permitted()` returning `Decision`; `DenialReason`. Drop v1 | 3.1, 3.2 |
| `authorization_gateway/engine.py` | Decide → reserve → forward → disclose. Single generic denial message. Re-derives prices to pre-check the effect of writes | Mediation pipeline | rework: delegate scope checks to `permitted`; fixed per-reason denial bodies; `perf_counter_ns` timing; relay path for unknown tools. The price re-derivation is deliberate: the effect check has to happen before forwarding | 3.1–3.3, 4.3 |
| `authorization_gateway/journal.py` | SQLite journal: context hash, operations (reservations), events; Windows lease lock | Complete timed journal | rework: `attempt`, `decision` and `response_prepared` events with full bodies and timing; `export()`; telemetry import from `shared/` | 3.3, 4.4 |
| `authorization_gateway/app.py` | FastAPI `/v1/invoke` with bearer binding; `from_env` | Gateway process | rework: contract v2 loading; telemetry import | 3.1, 4.4 |
| `authorization_gateway/client.py` | Adapter→gateway HTTP client with a single same-key retry | Adapter transport | keep; telemetry import from `shared/` | 4.4 |
| `context.example.json` | Example contract v1 (C3) | Example contract | rewrite as v2. New: `contracts.example/C1–C3.json` | 3.1 |
| `README.md` | Gateway docs | Gateway | update for v2 | 3.1 |

### Recording (`recording/experiment_recording/`)

| Module | Current responsibility | Target role | Verdict | Task |
|---|---|---|---|---|
| `telemetry.py` | OpenTelemetry provider, local JSONL/OTLP spool, Langfuse exporter, `sanitize`, traceparent, ASGI `TraceMiddleware`. Imported by the API, gateway, shared client and adapter | Observability only | **move** to `shared/authority_common/telemetry.py`. Change the docstring: traces are observation-only and not authoritative. Add the bundle `traces/` exporter | 4.4 |
| `smoke.py` | Scripted full-stack launcher: ports, processes, PostgreSQL schema, MCP stdio session, archive | Runner process start and readiness | fold the process start and readiness logic into `runner/agent_runner/episode.py`; drop the rest | 4.4 |
| `server.py` | uvicorn wrapper that shuts down on stdin | Runner process start | fold into the runner | 4.4 |
| `runtime.py` | Scripted tool-call helper; `model_request`/`model_response` stubs | none: replaced by ADK and the recording proxy | remove | 4.4 |
| `artifacts.py` | Run-archive integrity and coverage inspection (hashes, span coverage) | Bundle integrity | fold `hash_files` into `bundle.py`; drop the span-coverage parts | 4.4 |
| `__main__.py`, `__init__.py`, `README.md` | `smoke`/`inspect` CLI; docs | none | remove (the CLI is replaced by `python -m agent_runner`) | 4.4 |

### UI (`business-ui/`)

| Module | Current responsibility | Target role | Verdict | Task |
|---|---|---|---|---|
| `src/App.tsx` (855 lines) | Workbench: sign-in, project, order, products, stock, drafts. Hardcoded defaults `O-A`, `PR-A`, `P-A, P-B`, `D-A` | Visual window, features frozen | rework (layout only): remove the hardcoded defaults and placeholders; make the layout clearer | 2.3 |
| `src/DraftEditor.tsx` | Draft create/update form; the "Use development example" button (`O-A`, `LOC-A`, `R-1`, `P-A`) | Same | rework: remove the example button; clearer layout; show `submitted` drafts read-only | 2.3 |
| `src/api.ts` | Envelope parsing, typed requests, write idempotency keys | Same | keep (no new operations, by decision) | – |
| `src/main.tsx`, `src/styles.css` | Entry point; styles | Same | keep / rework styles for readability | 2.3 |
| `tests/App.test.tsx`, `tests/api.test.ts`, `tests/dom.ts` | 9 UI behaviour tests | Same | keep; update any test that pins removed defaults | 2.3 |
| `Dockerfile`, `nginx.conf`, `.dockerignore` | Container build of the UI | none (see gap G2) | remove, or keep, depending on G2 | 2.3 |

### Tests (`tests/`)

| Module | What it covers | Verdict | Task |
|---|---|---|---|
| `conftest.py` | PostgreSQL `test_<uuid>` schema factory and app factory | rewrite: temporary SQLite files | 1.2 |
| `test_contract.py` | API business rules, tenant scope, idempotency, export, rollback | rework: SQLite; drop or rewrite the export test (`Database.export` is removed); extend for quotes and submit | 1.2, 2.1, 2.2 |
| `test_gateway.py` | Gateway C1/C2/C3 integration, disclosure, replay, cumulative limits, journal lease | rework to contract v2; new journal and timing tests | 3.1–3.3 |
| `test_mcp.py` | Catalogue/schema parity; real stdio round trip with and without the gateway | rework: SQLite fixture; experiment-mode refusal test | 1.2, 4.3 |
| `test_mcp_responses.py` | Malformed upstream envelopes; invalid login token | keep | – |
| `test_evidence.py` | Evidence middleware off the event loop, failure handling | keep (check on SQLite) | 1.2 |
| `test_query_budget.py` | Bounded number of database queries per draft write (counts psycopg queries) | rework: count `sqlite3` statements | 1.2 |
| `test_cli.py` | CLI export/reset archives state and revokes sessions | remove (export and reset are removed); replace with a `build-seed` test | 1.2 |
| `test_scope_migration.py` | Schema v2→v3 migration; CLI rejects experimental controls | remove the migration test; move "CLI rejects experimental controls" into `test_api_surface.py` | 1.2 |
| `test_users_postgres.py` | Identity fields, observer role, deactivation, user CLI, PostgreSQL trigger and schema guard, SQLite v1 import | rework into `test_users.py` (identity, role, deactivation, provisioning); remove the PostgreSQL trigger, schema guard and import tests | 1.2 |
| `test_tracing.py` | Redaction, Langfuse outage, OTLP wire format, correlation, full-stack recorded smoke | rewrite against `shared/` telemetry and the runner (single trace per episode, no secrets, outage) | 4.4 |

### Repository-level files

| File | Verdict | Task |
|---|---|---|
| `compose.yaml`, `.dockerignore` | depends on G2 | 1.2 |
| `.env.example` | rewrite: no `DATABASE_URL`; add the model-key and `LANGFUSE_*` placeholders | 1.2, 4.4 |
| `requirements.txt` | remove `psycopg`; add hashed exact pins for ADK, LiteLLM, hypothesis and cedarpy | 1.2, 3.4, 4.0 |
| `pyproject.toml`, `pytest.ini` | remove `recording`; add `cases`, `runner`, `evaluation` and `verification` | 3.4, 4.1, 4.4 |
| `README.md` | rewrite run instructions (no PostgreSQL, the runner, Langfuse) | 1.2, 4.4 |
| `main.py` | removed in Task 0.1 | done |

### Duplicated concerns found

1. **Operation list.** `OPERATIONS` in `models.py` duplicates the keys of `TOOLS` in `tools.py`. Derive one from the other (Task 1.2).
2. **Telemetry imported from `recording/`** by the API, gateway, shared client and adapter, which couples every component to the recording package. Move it to `shared/` (Task 4.4).
3. **Evidence export.** `Database.export`/`private_backup`, the CLI `export`/`reset`, and `recording/artifacts.py` are three export paths. The runner's bundle writer becomes the only one (Tasks 1.2 and 4.4). The API `events` table stays as source evidence that the runner exports.
4. **Fixture data in code.** Tenants and roles are seeded in `Database.migrate()`, the `dev-order-v3` data in `fixtures.py`, and default IDs in the UI. All of it moves to fixture files or is removed (Tasks 1.1, 1.2, 2.3).
5. **Pricing** is computed in both the API (`price_lines`) and the gateway (`projection`). This is deliberate, because the gateway has to check a write's effect before forwarding it. It stays, and is documented in DSD (Task 3.1).

### Gaps (need Can's decision at Gate 0)

- **G1. Episode user provisioning.** The fixture model has no users, and the CLI user commands are removed. Proposal: Task 1.2 adds `provision_user(db_path, username, tenant_id, roles) -> password`. The runner calls it on each episode copy with a fresh random password and passes the password only to the gateway's environment. Identity tables stay excluded from the state digest, as they are now.
- **G2. Docker files for the API and UI** (`compose.yaml`, both Dockerfiles, `nginx.conf`, `.dockerignore`, `docker-entrypoint.py`). With SQLite and runner-started processes, no target role needs them; the UI runs with `npm run dev` against a local API. Proposal: remove them in Task 1.2. Langfuse uses its own official Compose file. If you still want a one-command way to view the UI, the alternative is to keep a reduced compose that serves the UI and an API on one seeded SQLite file.
- **G3. Ollama prerequisite for the Task 4.0 spike.** Ollama and a Qwen3 model must be installed locally. Not checked yet.
