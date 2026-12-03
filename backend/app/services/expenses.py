"""Validate shares and write an expense inside the caller's transaction."""

from fastapi import HTTPException
from sqlalchemy import select

from ..models import Expense, Membership, Share


def validate_expense(db, gid, data):
    ids = sorted(set(data.participants))
    if len(ids) != len(data.participants):
        raise HTTPException(422, "Choose each participant once")
    members = set(db.scalars(select(Membership.user_id).where(Membership.group_id == gid)))
    if data.payer_id not in members or not set(ids) <= members:
        raise HTTPException(422, "Payer and participants must belong to this group")
    return ids


def write_expense(db, gid, data, uid, request_id=None, fingerprint=None):
    ids = validate_expense(db, gid, data)
    amounts = split_amounts(data, ids)
    e = Expense(
        group_id=gid,
        title=data.title,
        amount=data.amount,
        split_mode=data.split_mode,
        payer_id=data.payer_id,
        occurred_on=data.occurred_on,
        creator_id=uid,
        request_id=request_id,
        fingerprint=fingerprint,
    )
    db.add(e)
    db.flush()
    for person in ids:
        db.add(
            Share(
                expense_id=e.id,
                user_id=person,
                amount=amounts[person],
                percentage_bps=data.split_values[person]
                if data.split_mode == "percentage"
                else None,
            )
        )
    db.flush()
    return e


def split_amounts(data, ids):
    if data.split_mode == "equal":
        if data.split_values is not None:
            raise HTTPException(422, "Equal splits do not accept custom shares")
        quotient, remainder = divmod(data.amount, len(ids))
        return {person: quotient + (index < remainder) for index, person in enumerate(ids)}
    values = data.split_values
    if values is None or set(values) != set(ids) or any(value < 0 for value in values.values()):
        raise HTTPException(422, "Enter a non-negative share for each selected member only")
    if data.split_mode == "exact":
        if sum(values.values()) != data.amount:
            raise HTTPException(422, "Exact shares must add up to the expense total")
        return values
    if sum(values.values()) != 10000:
        raise HTTPException(422, "Percentages must add up to 100%")
    amounts = {person: data.amount * values[person] // 10000 for person in ids}
    remaining = data.amount - sum(amounts.values())
    # Largest remainders receive the spare paise, with member ID breaking ties.
    ranked = sorted(ids, key=lambda person: (-(data.amount * values[person] % 10000), person))
    for person in ranked[:remaining]:
        amounts[person] += 1
    return amounts
