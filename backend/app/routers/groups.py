"""Groups API routes."""

import secrets

from fastapi import APIRouter, HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from ..dependencies import Db, Me, member
from ..models import Expense, Group, Item, Membership, Repayment, Share, User
from ..schemas import JoinInput, Named
from ..services.balances import balances

router = APIRouter()


@router.get("/api/groups")
def groups(db: Db, u: Me):
    return [
        dict(id=g.id, name=g.name)
        for g in db.scalars(select(Group).join(Membership).where(Membership.user_id == u.id))
    ]


@router.post("/api/groups", status_code=201)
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
                raise HTTPException(503, "Could not create a group ID. Please try again.")
    db.add(Membership(group_id=g.id, user_id=u.id))
    db.commit()
    return {"id": g.id, "name": g.name, "invite": g.invite, "join_code": g.join_code}


def join_group(db, g, uid):
    db.execute(update(Group).where(Group.id == g.id).values(name=Group.name))
    if not db.get(Membership, (g.id, uid)):
        db.add(Membership(group_id=g.id, user_id=uid))
    db.commit()
    return {"id": g.id, "name": g.name}


@router.post("/api/groups/join")
def join_by_code(data: JoinInput, db: Db, u: Me):
    g = db.scalar(select(Group).where(Group.join_code == data.code))
    if not g:
        raise HTTPException(404, "Group ID not found. Check the six characters and try again.")
    return join_group(db, g, u.id)


@router.post("/api/invites/{token}")
def join(token: str, db: Db, u: Me):
    g = db.scalar(select(Group).where(Group.invite == token))
    if not g:
        raise HTTPException(404, "Invite not found")
    return join_group(db, g, u.id)


@router.get("/api/groups/{gid}")
def group_detail(gid: int, db: Db, u: Me):
    member(db, gid, u.id)
    g = db.get(Group, gid)
    members = [
        {"id": m.id, "name": m.name}
        for m in db.scalars(
            select(User).join(Membership).where(Membership.group_id == gid).order_by(User.id)
        )
    ]
    expenses = []
    for e in db.scalars(select(Expense).where(Expense.group_id == gid).order_by(Expense.id.desc())):
        expenses.append(
            dict(
                id=e.id,
                title=e.title,
                amount=e.amount,
                payer_id=e.payer_id,
                split_mode=e.split_mode,
                occurred_on=e.occurred_on.isoformat(),
                created_at=e.created_at,
                shares=[
                    dict(user_id=s.user_id, amount=s.amount, percentage_bps=s.percentage_bps)
                    for s in db.scalars(select(Share).where(Share.expense_id == e.id))
                ],
            )
        )
    return dict(
        id=g.id,
        name=g.name,
        invite=g.invite,
        join_code=g.join_code,
        members=members,
        items=[
            dict(
                id=i.id,
                name=i.name,
                quantity=i.quantity,
                claimed_by=i.claimed_by,
                bought=i.bought,
                expense_id=i.expense_id,
            )
            for i in db.scalars(select(Item).where(Item.group_id == gid).order_by(Item.id.desc()))
        ],
        expenses=expenses,
        balances=balances(db, gid),
        repayments=[
            dict(
                id=r.id,
                from_id=r.from_id,
                to_id=r.to_id,
                amount=r.amount,
                occurred_on=r.occurred_on.isoformat(),
                created_at=r.created_at,
            )
            for r in db.scalars(
                select(Repayment).where(Repayment.group_id == gid).order_by(Repayment.id.desc())
            )
        ],
    )
