from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone


PBKDF2_ITERATIONS = 260_000
TOKEN_TTL_HOURS = 12
_active_tokens: dict[str, dict[str, object]] = {}


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    password_bytes = password.encode("utf-8")
    salt_bytes = salt.encode("utf-8")
    digest = hashlib.pbkdf2_hmac("sha256", password_bytes, salt_bytes, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations, salt, expected_hash = stored_hash.split("$")
    except ValueError:
        return False

    if algorithm != "pbkdf2_sha256":
        return False

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        int(iterations),
    )
    return hmac.compare_digest(digest.hex(), expected_hash)


def create_access_token(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=TOKEN_TTL_HOURS)
    _active_tokens[token] = {"user_id": user_id, "expires_at": expires_at}
    return token


def validate_access_token(token: str) -> int | None:
    token_data = _active_tokens.get(token)
    if token_data is None:
        return None

    expires_at = token_data["expires_at"]
    if not isinstance(expires_at, datetime) or expires_at < datetime.now(timezone.utc):
        _active_tokens.pop(token, None)
        return None

    user_id = token_data["user_id"]
    return int(user_id)
