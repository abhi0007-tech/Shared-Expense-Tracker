"""Expenses API routes."""

import hashlib
import json

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from ..dependencies import Db, Me, lock_group
from ..models import Expense, Item, Repayment
from ..schemas import ExpenseInput, PurchaseInput, RepayInput
from ..services.balances import balances
from ..services.expenses import write_expense

router = APIRouter()


@router.post("/api/groups/{gid}/expenses", status_code=201)
def add_expense(gid: int, data: ExpenseInput, db: Db, u: Me):
    lock_group(db, gid, u.id)
    e = write_expense(db, gid, data, u.id)
    db.commit()
    return {"id": e.id}


@router.post("/api/groups/{gid}/purchase")
def purchase(gid: int, data: PurchaseInput, db: Db, u: Me):
    lock_group(db, gid, u.id)
    canonical = data.model_dump(mode="json", exclude={"request_id"})
    # Older clients omitted dates; preserve their retry identity across midnight.
    if "occurred_on" not in data.model_fields_set:
        canonical.pop("occurred_on")
    for field in ("split_mode", "split_values"):
        if field not in data.model_fields_set:
            canonical.pop(field)
    canonical["item_ids"] = sorted(data.item_ids)
    canonical["participants"] = sorted(data.participants)
    fingerprint = hashlib.sha256(json.dumps(canonical, sort_keys=True).encode()).hexdigest()
    existing = db.scalar(
        select(Expense).where(Expense.group_id == gid, Expense.request_id == data.request_id)
    )
    if existing:
        if existing.creator_id != u.id or existing.fingerprint != fingerprint:
            raise HTTPException(409, "Request ID was used for a different purchase")
        return {"id": existing.id, "replayed": True}
    if len(set(data.item_ids)) != len(data.item_ids):
        raise HTTPException(422, "Select each item once")
    items = list(db.scalars(select(Item).where(Item.group_id == gid, Item.id.in_(data.item_ids))))
    if len(items) != len(data.item_ids) or any(i.bought for i in items):
        raise HTTPException(
            409, "Some selected items have already been bought or removed. Refresh your list."
        )
    # Items, expense and shares commit together; any exception rolls back the session.
    for item in items:
        item.bought = True
    db.flush()
    e = write_expense(db, gid, data, u.id, data.request_id, fingerprint)
    for item in items:
        item.expense_id = e.id
    db.commit()
    return {"id": e.id, "replayed": False}


@router.post("/api/groups/{gid}/repayments", status_code=201)
def repay(gid: int, data: RepayInput, db: Db, u: Me):
    lock_group(db, gid, u.id)
    if data.from_id != u.id:
        raise HTTPException(403, "Record repayments you made yourself")
    outstanding = next(
        (
            b["amount"]
            for b in balances(db, gid)
            if b["from_id"] == data.from_id and b["to_id"] == data.to_id
        ),
        0,
    )
    if data.amount > outstanding:
        raise HTTPException(422, "Repayment exceeds the outstanding debt")
    r = Repayment(group_id=gid, **data.model_dump())
    db.add(r)
    db.commit()
    return {"id": r.id}
