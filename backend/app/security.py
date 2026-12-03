"""Password hashing and signed login tokens."""

import os
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

secret = os.environ.get("SECRET_KEY")
if not secret:
    raise RuntimeError("Set SECRET_KEY to a random secret of at least 32 characters")
if len(secret) < 32:
    raise RuntimeError("SECRET_KEY must contain at least 32 characters")
passwords = PasswordHash.recommended()


def session_result(u):
    token = jwt.encode(
        {"sub": str(u.id), "exp": datetime.now(timezone.utc) + timedelta(days=7)},
        secret,
        algorithm="HS256",
    )
    return {"token": token, "user": {"id": u.id, "name": u.name, "username": u.username}}
