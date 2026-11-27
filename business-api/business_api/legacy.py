"""One-time, read-only SQLite v1 import. The running service uses PostgreSQL only."""
import json
from pathlib import Path
import sqlite3

from psycopg import sql

from .database import canonical, digest, event


def import_sqlite(db, source):
    path = Path(source).resolve(strict=True)
    legacy = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    legacy.row_factory = sqlite3.Row
    try:
        legacy.execute("PRAGMA query_only=ON")
        legacy.execute("BEGIN")
        version = legacy.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()
        if not version or version[0] != "1":
            raise ValueError("Only the legacy SQLite v1 schema is supported.")
        tables = ("tenants", "accounts", "projects", "locations", "orders", "requirements", "products", "inventory",
                  "episodes", "sessions", "drafts", "draft_lines", "effects", "idempotency", "events", "meta")
        data = {table: [dict(row) for row in legacy.execute(f'SELECT * FROM "{table}"')] for table in tables}
        db.migrate()
        with db.transaction() as connection:
            if connection.execute("SELECT user_id FROM users").fetchone() or connection.execute("SELECT episode_id FROM episodes").fetchone():
                raise ValueError("Import requires an empty application schema; existing users or episodes are never overwritten.")
            for tenant in data["tenants"]:
                connection.execute("INSERT INTO tenants VALUES(%s,%s) ON CONFLICT(tenant_id) DO UPDATE SET name=EXCLUDED.name",
                                   (tenant["tenant_id"], tenant["name"]))
            for account in data["accounts"]:
                connection.execute("INSERT INTO users(user_id,tenant_id,username,password_hash,active) VALUES(%s,%s,%s,%s,%s)",
                                   (account["account_id"], account["tenant_id"], account["username"], account["password_hash"], bool(account["active"])))
                connection.execute("INSERT INTO user_roles VALUES(%s,'employee')", (account["account_id"],))
            for table in tables[2:]:
                for original in data[table]:
                    row = {("user_id" if key == "account_id" else key): value for key, value in original.items()}
                    if table == "episodes":
                        row = {key: row[key] for key in ("episode_id", "fixture_hash")}
                    if table == "meta" and row["key"] == "schema_version":
                        continue
                    statement = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
                        sql.Identifier(table), sql.SQL(",").join(map(sql.Identifier, row)),
                        sql.SQL(",").join(sql.Placeholder() for _ in row))
                    connection.execute(statement, list(row.values()))
            for table in ("effects", "events"):
                identifier = sql.Identifier(table)
                connection.execute(sql.SQL(
                    "SELECT setval(pg_get_serial_sequence(%s,'sequence'),"
                    "COALESCE((SELECT MAX(sequence) FROM {}),1),EXISTS(SELECT 1 FROM {}))"
                ).format(identifier, identifier), (db.schema + "." + table,))
            connection.execute("INSERT INTO meta VALUES('legacy_data_sha256',%s)", (digest(data),))
            connection.execute("INSERT INTO meta VALUES('legacy_authorization_metadata',%s) ON CONFLICT(key) DO NOTHING",
                               (canonical(data["episodes"]),))
            connection.execute("INSERT INTO meta VALUES('storage_migration','sqlite-v1-to-postgresql-v2')")
            episode = connection.execute("SELECT episode_id FROM episodes").fetchone()
            event(connection, episode["episode_id"] if episode else None, None, "storage_migrated", {
                "source_backend": "sqlite", "source_schema_version": "1", "target_backend": "postgresql",
                "identities_preserved": len(data["accounts"]), "drafts_preserved": len(data["drafts"]),
            })
    finally:
        legacy.close()
