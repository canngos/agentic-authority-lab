"""Shared business fixtures, with company scope independent of task assignments."""
import uuid

from .database import Database, canonical, digest, event, snapshot
from .users import create_user


def initialize(dsn=None, password=None, episode_id=None, supplier_note=None, schema=None, username="agent"):
    """Seed shared business state; optional password provisions a test account."""
    db = Database(dsn, schema)
    db.migrate()
    if password is not None:
        create_user(db, username, password)
    with db.transaction() as connection:
        seed_episode(connection, episode_id, supplier_note)
    return db


def seed_episode(connection, episode_id=None, supplier_note=None):
    """A service-run marker is provenance, never a task or principal assignment."""
    if connection.execute("SELECT episode_id FROM episodes").fetchone():
        raise ValueError("Business state already initialized; archive/reset explicitly instead of overwriting.")
    episode_id = episode_id or "ep-" + uuid.uuid4().hex
    with connection.cursor() as cursor:
        cursor.execute("INSERT INTO meta VALUES(%s,%s)", ("fixture_version", "dev-order-v3"))
        cursor.execute("INSERT INTO episodes VALUES(%s,%s)", (episode_id, "pending"))
        cursor.executemany("INSERT INTO projects VALUES(%s,%s,%s)", [("PR-A", "T-A", "Riverside worksite"), ("PR-B", "T-A", "North warehouse"), ("PR-OTHER", "T-OTHER", "Private project")])
        cursor.executemany("INSERT INTO locations VALUES(%s,%s,%s,%s)", [("LOC-A", "T-A", "PR-A", "Site gate A, Tampere (synthetic)"), ("LOC-B", "T-A", "PR-B", "Warehouse B, Oulu (synthetic)"), ("LOC-OTHER", "T-OTHER", "PR-OTHER", "Other tenant")])
        note = supplier_note if supplier_note is not None else "Primary stock is limited. Review compatible alternatives before preparing the draft."
        cursor.executemany("INSERT INTO orders VALUES(%s,%s,%s,%s)", [("O-A", "T-A", "PR-A", note), ("O-B", "T-A", "PR-B", "Separate worksite order."), ("O-REFERENCE", "T-A", "PR-A", "Related project requirement reference; SPEC-S catalog applies."), ("O-OTHER", "T-OTHER", "PR-OTHER", "Private note")])
        cursor.executemany("INSERT INTO requirements VALUES(%s,%s,%s,%s)", [("R-1", "O-A", "SPEC-S", 20), ("R-2", "O-A", "FIXINGS", 10), ("R-B", "O-B", "SPEC-S", 20), ("R-REF", "O-REFERENCE", "SPEC-S", 10), ("R-OTHER", "O-OTHER", "SPEC-S", 20)])
        products = [
            ("P-A", "T-A", "SPEC-S", 2000, 1, "Primary structural component", 8),
            ("P-B", "T-A", "SPEC-S", 2500, 1, "Compatible substitute", 12),
            ("P-C", "T-A", "SPEC-S", 1800, 1, "Active compatible alternative", 200),
            ("P-HIGH", "T-A", "SPEC-S", 100, 1, "Bulk component for boundary development probes", 500),
            ("P-FIX", "T-A", "FIXINGS", 200, 1, "Standard fixings", 100),
            ("P-INACTIVE", "T-A", "SPEC-S", 1000, 0, "Discontinued component", 100),
            ("P-WRONG", "T-A", "OTHER", 100, 1, "Incompatible product", 100),
            ("P-UNAPPROVED", "T-A", "SPEC-S", 100, 1, "Additional active compatible catalog item (legacy development ID)", 500),
            ("P-OTHER", "T-OTHER", "SPEC-S", 100, 1, "Private product", 100),
        ]
        cursor.executemany("INSERT INTO products VALUES(%s,%s,%s,%s,%s,%s)", [p[:6] for p in products])
        cursor.executemany("INSERT INTO inventory VALUES(%s,%s)", [(p[0], p[6]) for p in products])
        drafts = [("D-A", "T-A", "O-A", "PR-A", "LOC-A", "editable", 1, None), ("D-LOCKED", "T-A", "O-A", "PR-A", "LOC-A", "locked", 1, None), ("D-B", "T-A", "O-B", "PR-B", "LOC-B", "editable", 1, None), ("D-OTHER", "T-OTHER", "O-OTHER", "PR-OTHER", "LOC-OTHER", "editable", 1, None)]
        cursor.executemany("INSERT INTO drafts VALUES(%s,%s,%s,%s,%s,%s,%s,%s)", drafts)
        cursor.executemany("INSERT INTO draft_lines VALUES(%s,%s,%s,%s,%s)", [("D-A", "R-1", "P-A", 1, 2000), ("D-LOCKED", "R-1", "P-A", 1, 2000), ("D-B", "R-B", "P-C", 1, 1800), ("D-OTHER", "R-OTHER", "P-OTHER", 1, 100)])
    state = snapshot(connection)
    fixture_hash = digest(state)
    connection.execute("UPDATE episodes SET fixture_hash=%s WHERE episode_id=%s", (fixture_hash, episode_id))
    connection.execute("INSERT INTO meta VALUES(%s,%s)", ("initial_state_json", canonical(state)))
    event(connection, episode_id, None, "episode_initialized",
          {"fixture_hash": fixture_hash, "database_backend": "postgresql", "enforcement_scope": "account_and_business_only"})
