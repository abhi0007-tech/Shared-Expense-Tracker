"""Auth API routes."""

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..dependencies import Db, Me
from ..models import User
from ..schemas import Login, Signup
from ..security import passwords, session_result

router = APIRouter()


@router.post("/api/signup", status_code=201)
def signup(data: Signup, db: Db):
    u = User(name=data.name, username=data.username, password_hash=passwords.hash(data.password))
    db.add(u)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "That username is taken. Please choose another.")
    return session_result(u)


@router.post("/api/login")
def login(data: Login, db: Db):
    u = db.scalar(select(User).where(User.username == data.username))
    if not u or not passwords.verify(data.password, u.password_hash):
        raise HTTPException(401, "Username or password is incorrect")
    return session_result(u)


@router.get("/api/me")
def me(u: Me):
    return {"id": u.id, "name": u.name, "username": u.username}
