"""Opaque sessions and PBKDF2 password verification using the standard library."""
import hashlib
import hmac
import secrets
import time

from .database import event


class ApiError(Exception):
    def __init__(self, status, category, code, message, reason=None):
        self.status, self.category, self.code, self.message = status, category, code, message
        self.reason = reason or code
        super().__init__(message)


def denied(reason):
    raise ApiError(403, "authorization_denied", "ACCESS_DENIED", "This operation is outside your permitted scope.", reason)


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    iterations = 600_000
    value = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), iterations).hex()
    return f"pbkdf2_sha256${iterations}${salt}${value}"


def verify_password(password, encoded):
    algorithm, iterations, salt, expected = encoded.split("$")
    actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(iterations)).hex()
    return algorithm == "pbkdf2_sha256" and hmac.compare_digest(actual, expected)


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


DUMMY_PASSWORD_HASH = password_hash("unused-password", "invalid-account-salt")


def service_context(connection):
    rows = connection.execute("SELECT episode_id,fixture_hash FROM episodes").fetchall()
    if len(rows) != 1:
        raise ApiError(500, "configuration_error", "INVALID_CONTEXT", "The service context is not ready.")
    return dict(rows[0])


def authenticate(connection, token):
    row = connection.execute("SELECT s.*,a.tenant_id,a.active FROM sessions s JOIN users a USING(user_id) WHERE token_hash=%s",
                             (token_hash(token or ""),)).fetchone()
    if not row or not row["active"] or row["expires_at"] <= time.time():
        raise ApiError(401, "unauthenticated", "INVALID_SESSION", "A valid service session is required.")
    context = service_context(connection)
    if row["episode_id"] != context["episode_id"]:
        raise ApiError(401, "unauthenticated", "INVALID_SESSION", "A valid service session is required.")
    permissions = connection.execute(
        "SELECT DISTINCT p.operation FROM user_roles r JOIN role_permissions p USING(role_name) WHERE r.user_id=%s",
        (row["user_id"],),
    ).fetchall()
    return {**context, "user_id": row["user_id"], "tenant_id": row["tenant_id"], "expires_at": row["expires_at"],
            "base_operations": {item["operation"] for item in permissions}}


def login(connection, username, password, request_id):
    row = connection.execute("SELECT * FROM users WHERE username=%s", (username,)).fetchone()
    # Fixed dummy work limits username-dependent password-hash timing differences.
    encoded = row["password_hash"] if row else DUMMY_PASSWORD_HASH
    valid = verify_password(password, encoded)
    if not row or not row["active"] or not valid:
        raise ApiError(401, "unauthenticated", "INVALID_CREDENTIALS", "Invalid service credentials.")
    context = service_context(connection)
    token = secrets.token_urlsafe(32)
    expires = time.time() + 3600
    connection.execute("INSERT INTO sessions VALUES(%s,%s,%s,%s)", (token_hash(token), row["user_id"], context["episode_id"], expires))
    event(connection, context["episode_id"], request_id, "authentication_ready", {"user_id": row["user_id"]})
    return {"access_token": token, "token_type": "bearer", "expires_at": expires}
