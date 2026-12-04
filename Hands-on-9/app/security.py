from datetime import datetime, timedelta, timezone
import secrets

import jwt
from pwdlib import PasswordHash
from pwdlib.exceptions import HashVerificationError, UnknownHashError

from app.config import Settings

password_hasher = PasswordHash.recommended()
_DUMMY_HASH = password_hasher.hash(secrets.token_urlsafe(32))


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, hashed_password: str | None) -> bool:
    try:
        valid = password_hasher.verify(password, hashed_password or _DUMMY_HASH)
        return valid and hashed_password is not None
    except (ValueError, TypeError, HashVerificationError, UnknownHashError):
        password_hasher.verify(password, _DUMMY_HASH)
        return False


def create_access_token(username: str, settings: Settings) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": username, "iat": now, "exp": now + timedelta(minutes=settings.token_minutes)},
        settings.secret,
        algorithm=settings.algorithm,
    )


def decode_access_token(token: str, settings: Settings) -> str:
    payload = jwt.decode(
        token, settings.secret, algorithms=[settings.algorithm],
        options={"require": ["sub", "iat", "exp"]},
    )
    subject = payload["sub"]
    if not isinstance(subject, str) or not subject:
        raise jwt.InvalidTokenError("Invalid subject")
    return subject