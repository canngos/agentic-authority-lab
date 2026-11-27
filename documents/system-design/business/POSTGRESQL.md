# PostgreSQL and user administration

**Date:** 10 November 2026
**Storage schema:** 3, shared account/business API.

The dedicated agentic_authority_lab database uses the existing local PostgreSQL server. Tables default to the authority_lab schema. Compose starts the API/UI, not another PostgreSQL server.

## Users and company scope

| Table | Meaning |
|---|---|
| users | user_id, username, password_hash, tenant_id, active, created_at |
| roles | Common role definitions |
| user_roles | User membership |
| role_permissions | Fixed company operation grants |

No user email/address fields exist. Passwords use salted PBKDF2 hashes and are verified, never decrypted. User listings and ordinary trace exports omit hashes. Provision users through trusted CLI; there is no registration/admin tool or endpoint.

Employee permits the eight operations; observer permits reads only. Resources are scoped to the authenticated user's tenant. A T-A employee can use O-A and O-B; T-OTHER resources remain inaccessible. No narrower account/project ACL is specified. These company roles are independent of task type and do not implement experimental C1 permissions.

Any active provisioned account can authenticate without an assigned-task/run-owner grant. The episodes table now stores only the service-run ID and fixture hash, for session generation and evidence correlation. It never restricts an account to a current order.

## Configuration and setup

The ignored .env holds DATABASE_URL, BUSINESS_API_SCHEMA, DATABASE_DOCKER_HOST and ports. The PostgreSQL service login differs from business users. Business passwords do not belong in API-server environment configuration.

Host Python commands use the connection URL's host (normally 127.0.0.1:5432). Compose overrides DATABASE_HOST with host.docker.internal by default to reach that same published port. Set DATABASE_DOCKER_HOST if a different network address is needed. Host commands do not automatically load .env.

For a new empty application schema:

    docker compose build
    docker compose run --rm --no-deps api python -m business_api.cli user-create --username agent --role employee
    docker compose run --rm --no-deps api python -m business_api.cli init
    docker compose up -d --wait

User creation prompts without echoing the password. Trusted automation can supply one password line with --password-stdin instead of placing it in arguments/environment. Skip creation/initialization for existing data. Startup migrates storage only; it never resets business state or creates/changes a user.

## Manage and inspect users

    docker compose exec api python -m business_api.cli users
    docker compose exec api python -m business_api.cli user-create --username colleague --role employee
    docker compose exec api python -m business_api.cli user-password --username agent

Password changes revoke that user's sessions. Deactivation blocks new and existing sessions. Role/tenant changes apply to requests and cached-response disclosure. A new colleague account has its company scope immediately; no task binding command is needed.

    SELECT user_id, username, tenant_id, active, created_at
    FROM authority_lab.users;

    SELECT u.username, r.role_name
    FROM authority_lab.users u
    JOIN authority_lab.user_roles r USING (user_id);

Login remains POST /v1/auth/login. Session inspection returns user_id. Full write responses require the account's detail-read permission; a write-only grant returns a minimal acknowledgment.

## Evidence, export and reset

PostgreSQL holds business records, identities, sessions, idempotency and the append-only operation evidence. The business-artifacts volume holds files/archives, not the database. Each intermediate committed mutation has before/after data and actor/request correlation; final snapshots are supplementary.

    docker compose exec api python -m business_api.cli export --output /data/exports/manual-check

    # Stop API/UI before reset.
    docker compose stop
    docker compose run --rm --no-deps api python -m business_api.cli reset --archive /data/archive
    docker compose up -d --wait

Reset archives old evidence and private table data, atomically replaces business/run state, and invalidates old sessions. Users, hashes, roles and tenants survive. Effect deltas are audit data, not enforced task quotas. The private JSON archive contains identity/session hashes; keep it separate from ordinary research exports and PostgreSQL server backups.

Business checks/writes/outbox remain atomic under a schema-scoped transaction advisory lock. See [Psycopg transactions](https://www.psycopg.org/psycopg3/docs/basic/transactions.html). Sequence gaps after rollback do not imply missing committed effects.

## Existing data and legacy import

Startup upgrades PostgreSQL schema 2 to 3 without reseeding or resetting business state. The old task/configuration/assigned-user fields are removed from active storage and retained as inert historical metadata. Existing users, drafts, sessions, effects and events remain. Optional legacy_authorization.json in exports describes history, never current permissions.

A one-time read-only SQLite v1 import remains available for an empty destination:

    # From business-api/, with DATABASE_URL set:
    ../.venv/Scripts/python.exe -m business_api.cli import-sqlite --source .runtime/business.sqlite

It preserves business data, hashes/IDs, replay/effect/event history and maps accounts.account_id to users.user_id. Retired assignment metadata is archived, not enforced. The SQLite source is untouched. No regular API request uses SQLite.

## Verification and deferred work

See the [responsibility review](AUTHORIZATION_REVIEW.md) for current regression results. Tests use uniquely generated PostgreSQL schemas, never drop the application database/public schema, and include real HTTP/MCP subprocesses. Test files and helper artifacts are cleaned after work.

The separate gateway is documented in [the gateway guide](../gateway/README.md). Experimental task-type tools (C1), standing arguments (C2), and trusted task records/fields/values/effects (C3) remain outside this API. ADK, independent scoring and collection remain later work.
