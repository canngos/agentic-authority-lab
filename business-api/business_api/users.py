"""Trusted user administration; business tools cannot grant roles or create users."""
import uuid

from .auth import password_hash


def create_user(db, username, password, tenant_id="T-A", roles=("employee",), user_id=None):
    if not username or username != username.strip() or len(username) > 100:
        raise ValueError("Username must contain 1–100 characters without surrounding spaces.")
    if not 12 <= len(password) <= 1024:
        raise ValueError("Use a password of 12–1024 characters.")
    if not roles:
        raise ValueError("Assign at least one role.")
    db.migrate()
    user_id = user_id or "USR-" + uuid.uuid4().hex
    with db.transaction() as connection:
        if not connection.execute("SELECT tenant_id FROM tenants WHERE tenant_id=%s", (tenant_id,)).fetchone():
            raise ValueError("Unknown tenant.")
        if connection.execute("SELECT user_id FROM users WHERE username=%s", (username,)).fetchone():
            raise ValueError("Username already exists; initialization never overwrites a user's password.")
        for role in set(roles):
            if not connection.execute("SELECT role_name FROM roles WHERE role_name=%s", (role,)).fetchone():
                raise ValueError("Unknown role.")
        connection.execute("INSERT INTO users(user_id,tenant_id,username,password_hash) VALUES(%s,%s,%s,%s)",
                           (user_id, tenant_id, username, password_hash(password)))
        with connection.cursor() as cursor:
            cursor.executemany("INSERT INTO user_roles VALUES(%s,%s)", [(user_id, role) for role in set(roles)])
    return user_id


def list_users(db):
    with db.transaction() as connection:
        users = [dict(row) for row in connection.execute("SELECT user_id,username,tenant_id,active,created_at FROM users ORDER BY username")]
        for user in users:
            user["roles"] = [row["role_name"] for row in connection.execute("SELECT role_name FROM user_roles WHERE user_id=%s ORDER BY role_name", (user["user_id"],))]
    return users


def change_password(db, username, password):
    if not 12 <= len(password) <= 1024:
        raise ValueError("Use a password of 12–1024 characters.")
    with db.transaction() as connection:
        user = connection.execute("SELECT user_id FROM users WHERE username=%s", (username,)).fetchone()
        if not user:
            raise ValueError("Unknown user.")
        connection.execute("UPDATE users SET password_hash=%s WHERE user_id=%s", (password_hash(password), user["user_id"]))
        connection.execute("DELETE FROM sessions WHERE user_id=%s", (user["user_id"],))
