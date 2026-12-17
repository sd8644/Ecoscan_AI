"""Password hashing and session-token helpers (standard library only)."""
import hashlib
import hmac
import re
import secrets

ITERATIONS = 200_000
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")
MIN_PASSWORD, MAX_PASSWORD = 6, 128


def hash_password(password: str, salt: bytes = None):
    """Returns (salt_hex, hash_hex) using PBKDF2-HMAC-SHA256."""
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return salt.hex(), digest.hex()


def verify_password(password: str, salt_hex: str, hash_hex: str) -> bool:
    _, digest = hash_password(password, bytes.fromhex(salt_hex))
    return hmac.compare_digest(digest, hash_hex)


def new_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Only the hash of a session token is stored, so a leaked database can't be used to log in."""
    return hashlib.sha256(token.encode()).hexdigest()
