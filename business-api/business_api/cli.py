"""Trusted PostgreSQL administration; never exposed as HTTP or MCP tools."""
import argparse
import getpass
import json
from pathlib import Path
import sys
import uuid

import psycopg
from psycopg import sql

from .database import Database, EPISODE_TABLES, write_json
from .fixtures import initialize, seed_episode
from .users import change_password, create_user, list_users


def read_password(args):
    if args.password_stdin:
        return sys.stdin.readline().rstrip("\r\n")
    password = getpass.getpass("Password (12–1024 characters): ")
    if password != getpass.getpass("Confirm password: "):
        raise ValueError("Passwords do not match.")
    return password


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("migrate", "users", "user-create", "user-password", "init", "reset", "export", "import-sqlite"):
        child = commands.add_parser(name)
        child.add_argument("--schema", help="Dedicated application schema; defaults to BUSINESS_API_SCHEMA.")
        if name in ("user-create", "user-password"):
            child.add_argument("--username", required=True)
            child.add_argument("--password-stdin", action="store_true",
                               help="Read one password line from trusted stdin instead of prompting.")
        if name == "user-create":
            child.add_argument("--tenant-id", default="T-A")
            child.add_argument("--role", action="append", choices=("employee", "observer"))
        if name in ("init", "reset"):
            child.add_argument("--supplier-note-file", type=Path)
        if name == "reset":
            child.add_argument("--archive", type=Path, required=True)
        if name == "export":
            child.add_argument("--output", type=Path, required=True)
        if name == "import-sqlite":
            child.add_argument("--source", type=Path, required=True)
    child = commands.add_parser("openapi")
    child.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "openapi":
            from .app import create_app
            args.output.parent.mkdir(parents=True, exist_ok=True)
            write_json(args.output, create_app().openapi())
            return
        db = Database(schema=args.schema)
        if args.command == "migrate":
            db.migrate()
            print(f"PostgreSQL schema {db.schema} is ready.")
        elif args.command == "user-create":
            user_id = create_user(db, args.username, read_password(args), args.tenant_id, args.role or ("employee",))
            print(f"Created user {args.username}; user_id={user_id}. Password was not printed.")
        elif args.command == "user-password":
            change_password(db, args.username, read_password(args))
            print("Password updated; the user's active sessions were revoked.")
        elif args.command == "users":
            print(json.dumps(list_users(db), indent=2, default=str))
        elif args.command == "export":
            db.export(args.output)
            print(f"Exported coherent evidence to {args.output}")
        elif args.command == "import-sqlite":
            from .legacy import import_sqlite
            import_sqlite(db, args.source)
            print("Imported legacy SQLite data into PostgreSQL; source file was not modified.")
        else:
            note = args.supplier_note_file.read_text(encoding="utf-8") if args.supplier_note_file else None
            if args.command == "init":
                initialize(db.dsn, supplier_note=note, schema=db.schema)
            else:
                # Stop API/adapter processes first. Identity/role tables survive
                # reset; the old episode and private state are archived first.
                with db.transaction() as connection:
                    previous = connection.execute("SELECT episode_id FROM episodes").fetchone()
                    if not previous:
                        raise ValueError("Reset requires an initialized episode.")
                    archive = args.archive / ("episode-" + uuid.uuid4().hex)
                    db.export(archive, connection)
                    db.private_backup(archive, connection)
                    connection.execute(sql.SQL("TRUNCATE TABLE {} RESTART IDENTITY").format(
                        sql.SQL(",").join(map(sql.Identifier, EPISODE_TABLES))))
                    connection.execute("DELETE FROM meta WHERE key <> 'schema_version'")
                    seed_episode(connection, supplier_note=note)
            print(f"Initialized shared business state in PostgreSQL schema {db.schema}.")
    except psycopg.Error:
        parser.exit(1, "Database operation failed; check PostgreSQL connectivity, schema and server logs.\n")
    except (ValueError, OSError) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
