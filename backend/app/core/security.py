from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import UTC, datetime

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

LEGACY_PASSWORD_HASH_ALGORITHM = "pbkdf2_sha256"
LEGACY_PASSWORD_HASH_ITERATIONS = 600_000
SESSION_TOKEN_BYTES = 32

password_hasher = PasswordHasher()


def hash_password(password: str, *, salt: str | None = None) -> str:
    if not password:
        raise ValueError("Password must not be blank.")

    if salt is None:
        return password_hasher.hash(password)

    password_salt = salt or secrets.token_urlsafe(24)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        password_salt.encode("utf-8"),
        LEGACY_PASSWORD_HASH_ITERATIONS,
    ).hex()
    return (
        f"{LEGACY_PASSWORD_HASH_ALGORITHM}${LEGACY_PASSWORD_HASH_ITERATIONS}$"
        f"{password_salt}${password_hash}"
    )


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations_text, salt, expected = stored_hash.split("$", maxsplit=3)
        iterations = int(iterations_text)
    except ValueError:
        try:
            return password_hasher.verify(stored_hash, password)
        except (InvalidHashError, VerificationError, VerifyMismatchError):
            return False

    if algorithm != LEGACY_PASSWORD_HASH_ALGORITHM:
        return False

    actual = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    ).hex()
    return hmac.compare_digest(actual, expected)


def password_needs_rehash(stored_hash: str) -> bool:
    if stored_hash.startswith(f"{LEGACY_PASSWORD_HASH_ALGORITHM}$"):
        return True
    try:
        return password_hasher.check_needs_rehash(stored_hash)
    except InvalidHashError:
        return True


def generate_session_token() -> str:
    return secrets.token_urlsafe(SESSION_TOKEN_BYTES)


def hash_session_token(token: str, secret_key: str) -> str:
    return hmac.new(secret_key.encode("utf-8"), token.encode("utf-8"), hashlib.sha256).hexdigest()


def is_expired(expires_at: datetime) -> bool:
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    return expires_at <= datetime.now(UTC)
