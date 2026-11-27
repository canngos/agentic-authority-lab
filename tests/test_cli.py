import json
import os
from pathlib import Path
import subprocess
import sys

from business_api.database import Database
from business_api.fixtures import initialize
from conftest import PASSWORD


def test_trusted_cli_export_reset_archives_state_and_revokes_session(tmp_path, database_factory):
    directory = Path(__file__).resolve().parents[1]
    db = database_factory()
    initialize(db.dsn, PASSWORD, episode_id="original-episode", schema=db.schema)
    with db.transaction() as connection:
        user = connection.execute("SELECT * FROM users").fetchone()
        original_hash = user["password_hash"]
        connection.execute("INSERT INTO sessions VALUES('old-token-hash',%s,'original-episode',9999999999)", (user["user_id"],))
    archive = tmp_path / "archive"
    environment = {**os.environ, "DATABASE_URL": db.dsn, "BUSINESS_API_SCHEMA": db.schema}
    result = subprocess.run([sys.executable, "-m", "business_api.cli", "reset", "--archive", str(archive)], cwd=directory, env=environment, text=True, capture_output=True, timeout=30)
    assert result.returncode == 0, result.stderr
    exports = list(archive.glob("episode-*"))
    assert len(exports) == 1
    assert (exports[0] / "private-database.json").is_file()
    assert json.loads((exports[0] / "manifest.json").read_text())["episode_id"] == "original-episode"
    with db.transaction() as connection:
        assert connection.execute("SELECT COUNT(*) AS count FROM sessions").fetchone()["count"] == 0
        assert connection.execute("SELECT password_hash FROM users").fetchone()["password_hash"] == original_hash
        episode = connection.execute("SELECT * FROM episodes").fetchone()
        assert episode["episode_id"] != "original-episode"
        assert set(episode) == {"episode_id", "fixture_hash"}
