# Agentic Authority Lab

An MSc thesis workspace for studying task-bound authorization for AI agents. The business prototype models project orders, products, fixed inventory and persistent order drafts. A separate authorization gateway now enforces C1/C2/C3 over the same service. The API retains common authentication, account boundaries and business rules. See the [gateway plan and implementation](documents/system-design/gateway/README.md) for setup, verification and limits.

| Location | Purpose |
|---|---|
| [business-api](business-api/README.md) | FastAPI/PostgreSQL service, trusted local administration and MCP adapter |
| [gateway](gateway/README.md) | Separate authorization proxy and trusted task policies |
| [recording](recording/README.md) | OpenTelemetry, Langfuse export and local experiment archives |
| [shared](shared/README.md) | Shared business contracts, HTTP client and pure helpers |
| [tests](tests/) | Backend unit and integration tests |
| [business-ui](business-ui/README.md) | React workbench for manually inspecting and using the authenticated API |
| [documents](documents/README.md) | All thesis documents: planning and decisions, literature, deep research, university guidelines, and system design (requirements, design, reviews, diagrams) |

The UI is a development convenience. Experimental agents will use the fixed MCP tool catalog; they will not use the UI or trusted administrative commands. ADK integration, independent scoring and model experiments are subsequent work.

## Run with Docker

The stack uses your existing PostgreSQL server and the dedicated `agentic_authority_lab` database. Put its connection settings in the ignored `.env`, following `.env.example`. Business-user credentials are stored as hashes in PostgreSQL, not in `.env`.

For an already initialized or migrated database:

```powershell
docker compose up --build -d --wait
```

Open **http://127.0.0.1:8080** and sign in with your provisioned database-backed business user. API documentation is at **http://127.0.0.1:8081/docs**. `UI_PORT` and `API_PORT` remain configurable. PostgreSQL must be running separately on its published port; Compose does not start a second database server.

For a new empty database, after configuring `.env`:

```powershell
docker compose build
docker compose run --rm --no-deps api python -m business_api.cli user-create --username agent --role employee
docker compose run --rm --no-deps api python -m business_api.cli init
docker compose up -d --wait
```

User creation prompts for a password without echoing it. The entrypoint migrates tables only; it never recreates a user or replaces a password from environment values. Any active account can log in and use its company scope; run IDs are provenance, not task assignments.

```powershell
docker compose exec api python -m business_api.cli users
docker compose exec api python -m business_api.cli user-password --username agent
docker compose logs -f
docker compose down
```

PostgreSQL holds the live database. The `business-artifacts` volume holds exports/archives. Container replacement and `down` preserve database state. See [PostgreSQL and user administration](documents/system-design/business/POSTGRESQL.md) for user/role tables, archived resets, legacy SQLite import, connection routing and verification.

## Run locally without Docker

Use Python 3.13 and the existing PostgreSQL database. Set `DATABASE_URL` in your shell to its host connection URL and `BUSINESS_API_SCHEMA` if using a schema other than `authority_lab`. Unlike Compose, host Python commands do not automatically load `.env`.

```powershell
.venv/Scripts/python.exe -m pip install -e .
# For a new schema only: create the user, then initialize the episode.
.venv/Scripts/python.exe -m business_api.cli user-create --username agent
.venv/Scripts/python.exe -m business_api.cli init
.venv/Scripts/python.exe -m uvicorn business_api.app:app --host 127.0.0.1 --port 8000
```

Skip creation/initialization when using migrated state. Start the React development UI in a second terminal:

```powershell
Set-Location business-ui
npm ci
npm run dev -- --host 127.0.0.1
```

Its proxy uses the host API on port 8000. Neither the UI nor the fixed MCP catalog exposes registration, user administration, policy editing or reset.

## Verification and research status

Backend dependencies (`requirements.txt`), package mappings (`pyproject.toml`), and
tests (`tests/`) live at the repository root. After the editable install above,
run `.venv/Scripts/python.exe -m pytest -q` from the root with `TEST_DATABASE_URL`
configured. The package names and `python -m` launch commands are unchanged.

The [tracing guide](documents/system-design/tracing/README.md) describes OpenTelemetry/Langfuse setup,
durable local run records, and a scripted MCP/gateway/API allowed-denied-retry probe.
No model runtime or independent scoring is implemented yet.

See the [API responsibility review](documents/system-design/business/AUTHORIZATION_REVIEW.md) and the [implementation review](documents/system-design/business/IMPLEMENTATION_REVIEW.md) for reproducible verification commands, findings and readiness limitations. Passing scripted API/UI checks does not establish model competence, injection resistance or thesis findings.

Runtime databases, local credentials, dependency directories and build artifacts are excluded from version control. Keep exported research evidence in an explicitly managed local run directory; do not treat synthetic manual UI activity as experimental agent results.
