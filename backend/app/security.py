"""Password hashing (Argon2) and JWT helpers.

Frontend demo passwords are replaced here by server-side Argon2 hashes; the
plaintext never leaves the database. Tokens are signed with HS256.
"""
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from .config import settings

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, hashed: str | None) -> bool:
    if not hashed:
        return False
    try:
        return pwd_context.verify(password, hashed)
    except Exception:
        return False


def create_token(user_id: str, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": user_id, "role": role, "exp": expire}
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


_REVOKED_TOKENS: set[str] = set()


def revoke_token(token: str) -> None:
    """Add a token to the revoked token blocklist."""
    if token:
        _REVOKED_TOKENS.add(token)


def is_token_revoked(token: str) -> bool:
    """Check if token is in the revocation blocklist."""
    return token in _REVOKED_TOKENS


def decode_token(token: str) -> dict | None:
    if is_token_revoked(token):
        return None
    try:
        return jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    except JWTError:
        return None
