"""Optional, idempotent fictional demo fixtures; never resets existing data."""

import os
import secrets

from sqlalchemy import select

from .db import Session
from .models import Group, Item, Membership, User
from .schemas import ExpenseInput
from .security import passwords
from .services.expenses import write_expense


def seed():
    if os.environ.get("SEED_DEMO", "").lower() != "true":
        return
    with Session() as db:
        if db.scalar(select(User).where(User.username == "asha")):
            # Update only known fictional demo credentials from the old branding.
            for user in db.scalars(
                select(User).where(User.username.in_(["asha", "rohan", "mira"]))
            ):
                if passwords.verify("kulfi-demo-2026", user.password_hash):
                    user.password_hash = passwords.hash("shared-demo-2026")
            db.commit()
            return
        users = [
            User(name=n, username=e, password_hash=passwords.hash("shared-demo-2026"))
            for n, e in [("Asha", "asha"), ("Rohan", "rohan"), ("Mira", "mira")]
        ]
        db.add_all(users)
        db.flush()
        g = Group(name="The Mango House", invite=secrets.token_urlsafe(24))
        db.add(g)
        db.flush()
        db.add_all([Membership(group_id=g.id, user_id=u.id) for u in users])
        db.flush()
        for name, quantity, claimer in [
            ("Oat milk", "2 cartons", users[0].id),
            ("Fresh strawberries", "1 box", None),
            ("Sourdough bread", "1 loaf", users[1].id),
            ("Coffee beans", "250 g", None),
            ("Dish soap", "1 refill", None),
        ]:
            db.add(Item(group_id=g.id, name=name, quantity=quantity, claimed_by=claimer))
        write_expense(
            db,
            g.id,
            ExpenseInput(
                title="Friday dinner",
                amount=90000,
                payer_id=users[0].id,
                participants=[u.id for u in users],
            ),
            users[0].id,
        )
        db.commit()


if __name__ == "__main__":
    seed()
