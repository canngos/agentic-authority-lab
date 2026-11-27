import json
import os
from pathlib import Path
import subprocess
import sys

from business_api.users import list_users
from conftest import PASSWORD, write, lines


def test_version_two_migration_retires_policy_without_losing_data(factory, tmp_path):
    client, db = factory()
    before = db.snapshot()
    users = list_users(db)
    # Reconstruct the previous storage shape in this isolated test schema only.
    # These are inert legacy records, not a configuration interface.
    with db.transaction() as connection:
        connection.execute("ALTER TABLE episodes ADD COLUMN user_id TEXT, ADD COLUMN task_id TEXT, ADD COLUMN configuration TEXT, ADD COLUMN policy_json TEXT")
        connection.execute("UPDATE episodes SET user_id=%s,task_id='TASK-A',configuration='C3',policy_json='not valid JSON'", (users[0]["user_id"],))
        connection.execute("UPDATE meta SET value='2' WHERE key='schema_version'")
        event_ids = [row["event_id"] for row in connection.execute("SELECT event_id FROM events ORDER BY sequence")]
    db.migrate()
    db.migrate()
    assert db.snapshot() == before
    assert list_users(db) == users
    assert client.get("/v1/orders/O-B").status_code == 200
    assert write(client, "PATCH", "/v1/drafts/D-B", {
        "expected_version": 1, "lines": lines(2, "P-C", "R-B")}).status_code == 200
    with db.transaction() as connection:
        columns = connection.execute("SELECT * FROM episodes LIMIT 0").description
        assert {column.name for column in columns} == {"episode_id", "fixture_hash"}
        legacy = connection.execute("SELECT value FROM meta WHERE key='legacy_authorization_metadata'").fetchone()
        assert json.loads(legacy["value"])[0]["policy_json"] == "not valid JSON"
        saved = {row["event_id"] for row in connection.execute("SELECT event_id FROM events")}
        assert set(event_ids) <= saved
        assert connection.execute("SELECT COUNT(*) AS count FROM events WHERE event_type='service_scope_migrated'").fetchone()["count"] == 1
    output = db.export(tmp_path / "export")
    assert (output / "legacy_authorization.json").is_file()
    manifest = json.loads((output / "manifest.json").read_text())
    assert "configuration" not in manifest and "supplied_policy_hash" not in manifest


def test_cli_rejects_experimental_controls_without_mutation(factory):
    _, db = factory()
    before = db.snapshot()
    env = {**os.environ, "DATABASE_URL": db.dsn, "BUSINESS_API_SCHEMA": db.schema}
    directory = Path(__file__).resolve().parents[1]
    for args in (["init", "--configuration", "C3"], ["init", "--policy", "anything.json"], ["policy-template"]):
        result = subprocess.run([sys.executable, "-m", "business_api.cli", *args], cwd=directory,
                                env=env, capture_output=True, text=True, timeout=30)
        assert result.returncode == 2
    assert db.snapshot() == before
