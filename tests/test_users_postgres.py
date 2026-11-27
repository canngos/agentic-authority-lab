import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

from fastapi.testclient import TestClient
from psycopg import errors, sql
import pytest

from business_api.app import create_app
from business_api.auth import verify_password
from business_api.database import Database, ALL_TABLES
from business_api.legacy import import_sqlite
from business_api.users import change_password, create_user, list_users
from conftest import PASSWORD, lines, write


def test_users_have_only_identity_fields_and_hash_passwords(factory, monkeypatch):
    client, db = factory()
    monkeypatch.setenv("BUSINESS_API_PASSWORD", "this-server-setting-is-ignored")
    with db.transaction() as connection:
        user = connection.execute("SELECT * FROM users").fetchone()
        assert set(user) == {"user_id", "tenant_id", "username", "password_hash", "active", "created_at"}
        assert user["password_hash"] != PASSWORD
        assert verify_password(PASSWORD, user["password_hash"])
    assert client.post("/v1/auth/login", json={"username": "agent", "password": PASSWORD}).status_code == 200
    assert client.post("/v1/auth/login", json={"username": "agent", "password": "this-server-setting-is-ignored"}).status_code == 401
    assert "password_hash" not in json.dumps(list_users(db), default=str)
    session = client.get("/v1/auth/session").json()["data"]
    assert session["user_id"] == user["user_id"] and "account_id" not in session


def test_database_observer_role_is_common_account_access(factory):
    client, db = factory()
    with db.transaction() as connection:
        user = connection.execute("SELECT user_id FROM users").fetchone()
        connection.execute("DELETE FROM user_roles WHERE user_id=%s", (user["user_id"],))
        connection.execute("INSERT INTO user_roles VALUES(%s,'observer')", (user["user_id"],))
    assert client.get("/v1/orders/O-A").status_code == 200
    assert write(client, "PATCH", "/v1/drafts/D-A", {"expected_version": 1, "lines": lines(2)}).status_code == 403


def test_database_deactivation_and_password_change_revoke_access(factory):
    client, db = factory()
    with db.transaction() as connection:
        connection.execute("UPDATE users SET active=FALSE")
    assert client.get("/v1/orders/O-A").status_code == 401
    assert client.post("/v1/auth/login", json={"username": "agent", "password": PASSWORD}).status_code == 401
    with db.transaction() as connection:
        connection.execute("UPDATE users SET active=TRUE")
    change_password(db, "agent", "replacement-test-password")
    assert client.get("/v1/orders/O-A").status_code == 401
    assert client.post("/v1/auth/login", json={"username": "agent", "password": PASSWORD}).status_code == 401
    assert client.post("/v1/auth/login", json={"username": "agent", "password": "replacement-test-password"}).status_code == 200


def test_other_user_can_authenticate_without_assignment(factory):
    client, db = factory()
    create_user(db, "another-user", PASSWORD)
    assert len(list_users(db)) == 2
    result = client.post("/v1/auth/login", json={"username": "another-user", "password": PASSWORD})
    assert result.status_code == 200
    assert client.get("/v1/orders/O-A").status_code == 200


def test_trusted_user_cli_uses_stdin_without_task_binding(database_factory):
    db = database_factory()
    directory = Path(__file__).resolve().parents[1]
    env = {**os.environ, "DATABASE_URL": db.dsn, "BUSINESS_API_SCHEMA": db.schema}
    created = subprocess.run([sys.executable, "-m", "business_api.cli", "user-create", "--username", "reader",
                              "--role", "observer", "--password-stdin"], input=PASSWORD + "\n",
                             cwd=directory, env=env, text=True, capture_output=True, timeout=30)
    assert created.returncode == 0, created.stderr
    assert PASSWORD not in created.stdout + created.stderr
    initialized = subprocess.run([sys.executable, "-m", "business_api.cli", "init"],
                                 cwd=directory, env=env, text=True, capture_output=True, timeout=30)
    assert initialized.returncode == 0, initialized.stderr
    with TestClient(create_app(db.dsn, db.schema)) as client:
        login = client.post("/v1/auth/login", json={"username": "reader", "password": PASSWORD})
        assert login.status_code == 200
        client.headers["Authorization"] = "Bearer " + login.json()["data"]["access_token"]
        assert client.get("/v1/orders/O-A").status_code == 200
        assert write(client, "POST", "/v1/orders/O-A/drafts", {"lines": lines(1), "delivery_location_id": "LOC-A"}).status_code == 403


def test_postgresql_parent_trigger_and_schema_guard(factory):
    _, db = factory()
    with pytest.raises(errors.CheckViolation):
        with db.transaction() as connection:
            connection.execute("UPDATE drafts SET order_id='O-B' WHERE draft_id='D-A'")
    with pytest.raises(ValueError):
        Database(db.dsn, "public")
    with pytest.raises(ValueError):
        Database(db.dsn, 'bad; DROP SCHEMA public')


def test_sqlite_import_preserves_data_identity_and_source(factory, database_factory, tmp_path):
    client, original = factory()
    created = write(client, "POST", "/v1/orders/O-A/drafts", {"lines": lines(1), "delivery_location_id": "LOC-A"})
    assert created.status_code == 201
    source = tmp_path / "legacy.sqlite"
    original_user_id = list_users(original)[0]["user_id"]
    with sqlite3.connect(source) as legacy, original.transaction() as connection:
        for table in ALL_TABLES:
            if table in ("roles", "user_roles", "role_permissions"):
                continue
            rows = [dict(row) for row in connection.execute(sql.SQL("SELECT * FROM {}").format(sql.Identifier(table)))]
            if table == "users":
                for row in rows:
                    row.pop("created_at")
            if table == "episodes":
                for row in rows:
                    row.update(user_id=original_user_id, task_id="TASK-A", configuration="C3", policy_json="{}")
            rows = [{("account_id" if key == "user_id" else key): value for key, value in row.items()} for row in rows]
            target = "accounts" if table == "users" else table
            if not rows:
                columns = [column.name for column in connection.execute(sql.SQL("SELECT * FROM {} LIMIT 0").format(sql.Identifier(table))).description]
            else:
                columns = list(rows[0])
            legacy.execute(f'CREATE TABLE "{target}" (' + ','.join(f'"{column}"' for column in columns) + ')')
            legacy.executemany(f'INSERT INTO "{target}" VALUES(' + ','.join('?' for _ in columns) + ')',
                               [list(row.values()) for row in rows])
        legacy.execute("UPDATE meta SET value='1' WHERE key='schema_version'")
    before_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    imported = database_factory()
    import_sqlite(imported, source)
    assert imported.snapshot()["state"] == original.snapshot()["state"]
    assert hashlib.sha256(source.read_bytes()).hexdigest() == before_hash
    assert list_users(imported)[0]["user_id"] == list_users(original)[0]["user_id"]
    with TestClient(create_app(imported.dsn, imported.schema)) as imported_client:
        result = imported_client.post("/v1/auth/login", json={"username": "agent", "password": PASSWORD})
        assert result.status_code == 200
    with pytest.raises(ValueError):
        import_sqlite(imported, source)
