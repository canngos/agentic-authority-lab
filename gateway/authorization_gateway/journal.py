"""Private durable reservations and correlation evidence, one context per file."""
import json
import sqlite3
import os
from authority_common.serialization import canonical, digest, utc_now
from experiment_recording.telemetry import correlation, record, sanitize, traced, payload, annotate


class Journal:
    def __init__(self, path, context):
        # One live worker owns each journal. OS locks release on process death.
        self.lease = open(str(path) + ".lock", "a+b")
        self.lease.seek(0)
        if os.name == "nt":
            import msvcrt
            if os.path.getsize(str(path) + ".lock") == 0:
                self.lease.write(b"0")
                self.lease.flush()
                self.lease.seek(0)
            msvcrt.locking(self.lease.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(self.lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.db = sqlite3.connect(path, isolation_level=None, timeout=0, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS context(hash TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS operations(key TEXT PRIMARY KEY, hash TEXT NOT NULL,
                state TEXT NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS events(sequence INTEGER PRIMARY KEY, time TEXT, payload TEXT);
        """)
        fingerprint = digest(context.model_dump())
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute("SELECT hash FROM context").fetchone()
            if row is None:
                self.db.execute("INSERT INTO context VALUES(?)", (fingerprint,))
            elif row["hash"] != fingerprint:
                raise ValueError("Journal belongs to another immutable context")
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            self.close()
            raise

    @traced("gateway.journal.read")
    def get(self, key):
        row = self.db.execute("SELECT * FROM operations WHERE key=?", (key,)).fetchone()
        return dict(row) | {"payload": json.loads(row["payload"])} if row else None

    @traced("gateway.journal.read")
    def committed(self):
        return [json.loads(row[0]) for row in self.db.execute("SELECT payload FROM operations WHERE state='done'")]

    def event(self, **values):
        values = sanitize({**values, "trace": correlation()})
        self.db.execute("INSERT INTO events(time,payload) VALUES(?,?)", (utc_now(), canonical(values)))
        record("gateway_event", value=values)
        if values.get("type") == "attempt":
            payload("gateway_arguments", {"tool": values["tool"], "arguments": values["arguments"]})
        elif values.get("type") in ("authorized", "authorization_denied"):
            annotate(decision=values["type"])
        elif values.get("type") == "response_prepared":
            payload("gateway_response", values["response"])

    @traced("gateway.journal.reserve")
    def reserve(self, key, fingerprint, payload):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            if self.db.execute("SELECT 1 FROM operations WHERE state='pending'").fetchone():
                raise ValueError("Unresolved operation")
            self.db.execute("INSERT INTO operations VALUES(?,?, 'pending', ?)", (key, fingerprint, canonical(payload)))
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    @traced("gateway.journal.finish")
    def finish(self, key, state, payload):
        self.db.execute("UPDATE operations SET state=?,payload=? WHERE key=?", (state, canonical(payload), key))

    def close(self):
        self.db.close()
        self.lease.close()
