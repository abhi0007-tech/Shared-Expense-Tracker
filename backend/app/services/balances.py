"""Calculate pairwise balances after expenses and repayments."""

from sqlalchemy import select

from ..models import Expense, Repayment, Share


def balances(db, gid):
    net = {}

    def add(debtor, creditor, amount):
        if debtor == creditor:
            return
        a, b = sorted((debtor, creditor))
        net[(a, b)] = net.get((a, b), 0) + (amount if debtor == a else -amount)

    for share, expense in db.execute(
        select(Share, Expense).join(Expense).where(Expense.group_id == gid)
    ):
        add(share.user_id, expense.payer_id, share.amount)
    for r in db.scalars(select(Repayment).where(Repayment.group_id == gid)):
        add(r.from_id, r.to_id, -r.amount)
    return [
        {"from_id": a if n > 0 else b, "to_id": b if n > 0 else a, "amount": abs(n)}
        for (a, b), n in sorted(net.items())
        if n
    ]
