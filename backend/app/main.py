import hashlib
import json
import os
import secrets
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated, Literal

import jwt
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, StrictInt, field_validator
from pwdlib import PasswordHash
from sqlalchemy import select, update, delete, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DBSession
from .db import get_db
from .models import User, Group, Membership, Item, Expense, Share, Repayment, today

secret = os.environ.get('SECRET_KEY')
if not secret:
    raise RuntimeError('Set SECRET_KEY to a random secret of at least 32 characters')
if len(secret) < 32:
    raise RuntimeError('SECRET_KEY must contain at least 32 characters')
passwords = PasswordHash.recommended()
app = FastAPI(title='Shared Space · Shared Shopping & Expenses')
Db = Annotated[DBSession, Depends(get_db)]
bearer = HTTPBearer()

def current_user(db: Db, auth: Annotated[HTTPAuthorizationCredentials, Depends(bearer)]):
    try:
        data = jwt.decode(auth.credentials, secret, algorithms=['HS256'])
        user = db.get(User, int(data['sub']))
        if not user:
            raise ValueError()
        return user
    except (jwt.PyJWTError, ValueError, KeyError):
        raise HTTPException(401, 'Please sign in again')
Me = Annotated[User, Depends(current_user)]

def member(db, gid, uid):
    if not db.get(Membership, (gid, uid)):
        raise HTTPException(403, 'Only group members can access this group')

def lock_group(db, gid, uid):
    member(db, gid, uid)
    # A database write lock serializes group mutations, including request-ID checks.
    # Works on PostgreSQL across workers and on SQLite for optional local smoke tests.
    db.execute(update(Group).where(Group.id == gid).values(name=Group.name))

class Login(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern=r'^[a-z0-9][a-z0-9._-]*$')
    password: str = Field(min_length=1, max_length=128)
    @field_validator('username', mode='before')
    @classmethod
    def username_valid(cls, value):
        return value.strip().lower() if isinstance(value, str) else value
class Signup(Login):
    name: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=8, max_length=128)
    @field_validator('name')
    @classmethod
    def name_valid(cls, value):
        if not value.strip():
            raise ValueError('Name cannot be blank')
        return value.strip()
class Named(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    @field_validator('name')
    @classmethod
    def nonblank(cls, v):
        if not v.strip():
            raise ValueError('Name cannot be blank')
        return v.strip()
class ItemInput(Named):
    quantity: str = Field(default='1', min_length=1, max_length=80)
class JoinInput(BaseModel):
    code: str = Field(min_length=6, max_length=6, pattern=r'^[A-HJ-NP-Z2-9]{6}$')
    @field_validator('code', mode='before')
    @classmethod
    def normalize(cls, value):
        return value.strip().upper() if isinstance(value, str) else value
class ExpenseInput(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    amount: StrictInt = Field(gt=0, le=100_000_000)
    payer_id: int
    participants: list[int] = Field(min_length=1, max_length=100)
    occurred_on: date = Field(default_factory=today)
    split_mode: Literal['equal', 'percentage', 'exact'] = 'equal'
    split_values: dict[int, StrictInt] | None = None
    @field_validator('title')
    @classmethod
    def nonblank_title(cls, value):
        if not value.strip():
            raise ValueError('Describe this expense')
        return value.strip()
class PurchaseInput(ExpenseInput):
    item_ids: list[int] = Field(min_length=1, max_length=100)
    request_id: str = Field(min_length=16, max_length=64)
class RepayInput(BaseModel):
    from_id: int
    to_id: int
    amount: StrictInt = Field(gt=0, le=100_000_000)
    occurred_on: date = Field(default_factory=today)

def session_result(u):
    token = jwt.encode({'sub': str(u.id), 'exp': datetime.now(timezone.utc) + timedelta(days=7)}, secret, algorithm='HS256')
    return {'token': token, 'user': {'id': u.id, 'name': u.name, 'username': u.username}}

@app.get('/api/health')
def health(db: Db):
    db.execute(text('SELECT 1'))
    return {'status': 'ok'}

@app.post('/api/signup', status_code=201)
def signup(data: Signup, db: Db):
    u = User(name=data.name, username=data.username, password_hash=passwords.hash(data.password))
    db.add(u)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'That username is taken. Please choose another.')
    return session_result(u)

@app.post('/api/login')
def login(data: Login, db: Db):
    u = db.scalar(select(User).where(User.username == data.username))
    if not u or not passwords.verify(data.password, u.password_hash):
        raise HTTPException(401, 'Username or password is incorrect')
    return session_result(u)

@app.get('/api/me')
def me(u: Me):
    return {'id': u.id, 'name': u.name, 'username': u.username}

@app.get('/api/groups')
def groups(db: Db, u: Me):
    return [dict(id=g.id, name=g.name) for g in db.scalars(select(Group).join(Membership).where(Membership.user_id == u.id))]

@app.post('/api/groups', status_code=201)
def create_group(data: Named, db: Db, u: Me):
    for attempt in range(10):
        try:
            with db.begin_nested():
                g = Group(name=data.name, invite=secrets.token_urlsafe(24))
                db.add(g)
                db.flush()
            break
        except IntegrityError:
            if attempt == 9:
                raise HTTPException(503, 'Could not create a group ID. Please try again.')
    db.add(Membership(group_id=g.id, user_id=u.id))
    db.commit()
    return {'id': g.id, 'name': g.name, 'invite': g.invite, 'join_code': g.join_code}

def join_group(db, g, uid):
    db.execute(update(Group).where(Group.id == g.id).values(name=Group.name))
    if not db.get(Membership, (g.id, uid)):
        db.add(Membership(group_id=g.id, user_id=uid))
    db.commit()
    return {'id': g.id, 'name': g.name}

@app.post('/api/groups/join')
def join_by_code(data: JoinInput, db: Db, u: Me):
    g = db.scalar(select(Group).where(Group.join_code == data.code))
    if not g:
        raise HTTPException(404, 'Group ID not found. Check the six characters and try again.')
    return join_group(db, g, u.id)

@app.post('/api/invites/{token}')
def join(token: str, db: Db, u: Me):
    g = db.scalar(select(Group).where(Group.invite == token))
    if not g:
        raise HTTPException(404, 'Invite not found')
    return join_group(db, g, u.id)

def balances(db, gid):
    net = {}
    def add(debtor, creditor, amount):
        if debtor == creditor:
            return
        a, b = sorted((debtor, creditor))
        net[(a, b)] = net.get((a, b), 0) + (amount if debtor == a else -amount)
    for share, expense in db.execute(select(Share, Expense).join(Expense).where(Expense.group_id == gid)):
        add(share.user_id, expense.payer_id, share.amount)
    for r in db.scalars(select(Repayment).where(Repayment.group_id == gid)):
        add(r.from_id, r.to_id, -r.amount)
    return [{'from_id': a if n > 0 else b, 'to_id': b if n > 0 else a, 'amount': abs(n)} for (a, b), n in sorted(net.items()) if n]

@app.get('/api/groups/{gid}')
def group_detail(gid: int, db: Db, u: Me):
    member(db, gid, u.id)
    g = db.get(Group, gid)
    members = [{'id': m.id, 'name': m.name} for m in db.scalars(select(User).join(Membership).where(Membership.group_id == gid).order_by(User.id))]
    expenses = []
    for e in db.scalars(select(Expense).where(Expense.group_id == gid).order_by(Expense.id.desc())):
        expenses.append(dict(id=e.id, title=e.title, amount=e.amount, payer_id=e.payer_id, split_mode=e.split_mode, occurred_on=e.occurred_on.isoformat(), created_at=e.created_at, shares=[dict(user_id=s.user_id, amount=s.amount, percentage_bps=s.percentage_bps) for s in db.scalars(select(Share).where(Share.expense_id == e.id))]))
    return dict(id=g.id, name=g.name, invite=g.invite, join_code=g.join_code, members=members,
        items=[dict(id=i.id, name=i.name, quantity=i.quantity, claimed_by=i.claimed_by, bought=i.bought, expense_id=i.expense_id) for i in db.scalars(select(Item).where(Item.group_id == gid).order_by(Item.id.desc()))],
        expenses=expenses, balances=balances(db, gid), repayments=[dict(id=r.id, from_id=r.from_id, to_id=r.to_id, amount=r.amount, occurred_on=r.occurred_on.isoformat(), created_at=r.created_at) for r in db.scalars(select(Repayment).where(Repayment.group_id == gid).order_by(Repayment.id.desc()))])

@app.post('/api/groups/{gid}/items', status_code=201)
def add_item(gid: int, data: ItemInput, db: Db, u: Me):
    member(db, gid, u.id)
    i = Item(group_id=gid, name=data.name, quantity=data.quantity)
    db.add(i)
    db.commit()
    return {'id': i.id}

def item_for_write(db, gid, iid, uid):
    lock_group(db, gid, uid)
    item = db.scalar(select(Item).where(Item.id == iid, Item.group_id == gid))
    if not item:
        raise HTTPException(404, 'Item not found')
    if item.bought:
        raise HTTPException(409, 'This item has already been bought')
    return item

@app.patch('/api/groups/{gid}/items/{iid}')
def edit_item(gid: int, iid: int, data: ItemInput, db: Db, u: Me):
    i = item_for_write(db, gid, iid, u.id)
    i.name, i.quantity = data.name, data.quantity
    db.commit()
    return {'ok': True}

@app.delete('/api/groups/{gid}/items/{iid}')
def remove_item(gid: int, iid: int, db: Db, u: Me):
    i = item_for_write(db, gid, iid, u.id)
    db.delete(i)
    db.commit()
    return {'ok': True}

@app.post('/api/groups/{gid}/items/{iid}/{action}')
def item_action(gid: int, iid: int, action: str, db: Db, u: Me):
    i = item_for_write(db, gid, iid, u.id)
    if action == 'claim':
        if i.claimed_by and i.claimed_by != u.id:
            raise HTTPException(409, f'Already claimed by {db.get(User, i.claimed_by).name}')
        i.claimed_by = u.id
    elif action == 'release':
        if i.claimed_by != u.id:
            raise HTTPException(403, 'You can only release your own claim')
        i.claimed_by = None
    elif action == 'bought':
        i.bought = True
    else:
        raise HTTPException(404, 'Unknown action')
    db.commit()
    return {'ok': True}

def validate_expense(db, gid, data):
    ids = sorted(set(data.participants))
    if len(ids) != len(data.participants):
        raise HTTPException(422, 'Choose each participant once')
    members = set(db.scalars(select(Membership.user_id).where(Membership.group_id == gid)))
    if data.payer_id not in members or not set(ids) <= members:
        raise HTTPException(422, 'Payer and participants must belong to this group')
    return ids

def write_expense(db, gid, data, uid, request_id=None, fingerprint=None):
    ids = validate_expense(db, gid, data)
    amounts = split_amounts(data, ids)
    e = Expense(group_id=gid, title=data.title, amount=data.amount, split_mode=data.split_mode, payer_id=data.payer_id, occurred_on=data.occurred_on, creator_id=uid, request_id=request_id, fingerprint=fingerprint)
    db.add(e)
    db.flush()
    for person in ids:
        db.add(Share(expense_id=e.id, user_id=person, amount=amounts[person], percentage_bps=data.split_values[person] if data.split_mode == 'percentage' else None))
    db.flush()
    return e

def split_amounts(data, ids):
    if data.split_mode == 'equal':
        if data.split_values is not None:
            raise HTTPException(422, 'Equal splits do not accept custom shares')
        quotient, remainder = divmod(data.amount, len(ids))
        return {person: quotient + (index < remainder) for index, person in enumerate(ids)}
    values = data.split_values
    if values is None or set(values) != set(ids) or any(value < 0 for value in values.values()):
        raise HTTPException(422, 'Enter a non-negative share for each selected member only')
    if data.split_mode == 'exact':
        if sum(values.values()) != data.amount:
            raise HTTPException(422, 'Exact shares must add up to the expense total')
        return values
    if sum(values.values()) != 10000:
        raise HTTPException(422, 'Percentages must add up to 100%')
    amounts = {person: data.amount * values[person] // 10000 for person in ids}
    remaining = data.amount - sum(amounts.values())
    # Largest remainders receive the spare paise, with member ID breaking ties.
    ranked = sorted(ids, key=lambda person: (-(data.amount * values[person] % 10000), person))
    for person in ranked[:remaining]:
        amounts[person] += 1
    return amounts

@app.post('/api/groups/{gid}/expenses', status_code=201)
def add_expense(gid: int, data: ExpenseInput, db: Db, u: Me):
    lock_group(db, gid, u.id)
    e = write_expense(db, gid, data, u.id)
    db.commit()
    return {'id': e.id}

@app.post('/api/groups/{gid}/purchase')
def purchase(gid: int, data: PurchaseInput, db: Db, u: Me):
    lock_group(db, gid, u.id)
    canonical = data.model_dump(mode='json', exclude={'request_id'})
    # Older clients omitted dates; preserve their retry identity across midnight.
    if 'occurred_on' not in data.model_fields_set:
        canonical.pop('occurred_on')
    for field in ('split_mode', 'split_values'):
        if field not in data.model_fields_set:
            canonical.pop(field)
    canonical['item_ids'] = sorted(data.item_ids)
    canonical['participants'] = sorted(data.participants)
    fingerprint = hashlib.sha256(json.dumps(canonical, sort_keys=True).encode()).hexdigest()
    existing = db.scalar(select(Expense).where(Expense.group_id == gid, Expense.request_id == data.request_id))
    if existing:
        if existing.creator_id != u.id or existing.fingerprint != fingerprint:
            raise HTTPException(409, 'Request ID was used for a different purchase')
        return {'id': existing.id, 'replayed': True}
    if len(set(data.item_ids)) != len(data.item_ids):
        raise HTTPException(422, 'Select each item once')
    items = list(db.scalars(select(Item).where(Item.group_id == gid, Item.id.in_(data.item_ids))))
    if len(items) != len(data.item_ids) or any(i.bought for i in items):
        raise HTTPException(409, 'Some selected items have already been bought or removed. Refresh your list.')
    # Items, expense and shares commit together; any exception rolls back the session.
    for item in items:
        item.bought = True
    db.flush()
    e = write_expense(db, gid, data, u.id, data.request_id, fingerprint)
    for item in items:
        item.expense_id = e.id
    db.commit()
    return {'id': e.id, 'replayed': False}

@app.post('/api/groups/{gid}/repayments', status_code=201)
def repay(gid: int, data: RepayInput, db: Db, u: Me):
    lock_group(db, gid, u.id)
    if data.from_id != u.id:
        raise HTTPException(403, 'Record repayments you made yourself')
    outstanding = next((b['amount'] for b in balances(db, gid) if b['from_id'] == data.from_id and b['to_id'] == data.to_id), 0)
    if data.amount > outstanding:
        raise HTTPException(422, 'Repayment exceeds the outstanding debt')
    r = Repayment(group_id=gid, **data.model_dump())
    db.add(r)
    db.commit()
    return {'id': r.id}

dist = Path(__file__).resolve().parents[2] / 'frontend' / 'dist'
if dist.exists():
    app.mount('/assets', StaticFiles(directory=dist / 'assets'), name='assets')
    @app.get('/{path:path}')
    def frontend(path: str):
        if path.startswith('api/'):
            raise HTTPException(404, 'Not found')
        return FileResponse(dist / 'index.html')
