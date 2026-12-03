"""Authentication, database sessions, and group authorization."""

from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import update
from sqlalchemy.orm import Session as DBSession

from .db import get_db
from .models import Group, Membership, User
from .security import secret

Db = Annotated[DBSession, Depends(get_db)]
bearer = HTTPBearer()


def current_user(db: Db, auth: Annotated[HTTPAuthorizationCredentials, Depends(bearer)]):
    try:
        data = jwt.decode(auth.credentials, secret, algorithms=["HS256"])
        user = db.get(User, int(data["sub"]))
        if not user:
            raise ValueError()
        return user
    except (jwt.PyJWTError, ValueError, KeyError):
        raise HTTPException(401, "Please sign in again")


Me = Annotated[User, Depends(current_user)]


def member(db, gid, uid):
    if not db.get(Membership, (gid, uid)):
        raise HTTPException(403, "Only group members can access this group")


def lock_group(db, gid, uid):
    member(db, gid, uid)
    # A database write lock serializes group mutations, including request-ID checks.
    # Works on PostgreSQL across workers and on SQLite for optional local smoke tests.
    db.execute(update(Group).where(Group.id == gid).values(name=Group.name))
