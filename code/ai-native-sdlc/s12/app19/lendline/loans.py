from datetime import timedelta

from . import copies, fines, holds, members
from .clock import stamp
from .db import insert, one, rows
from .errors import not_found, refused


def get(ctx, id_):
    loan = one(ctx.db, "SELECT * FROM loans WHERE id = ?", id_)
    if not loan:
        raise not_found("loan", id_)
    return loan


def open_for_member(ctx, member_id, after=0, limit=50):
    return rows(ctx.db, "SELECT * FROM loans WHERE member_id = ? AND returned_at IS NULL AND id > ? ORDER BY id LIMIT ?",
                member_id, after, limit)


def history(ctx, member_id, after=0, limit=50):
    """Returned loans, oldest first."""
    return rows(ctx.db, "SELECT * FROM loans WHERE member_id = ? AND returned_at IS NOT NULL AND id > ? ORDER BY id LIMIT ?",
                member_id, after, limit)


def count_open(ctx, member_id):
    return one(ctx.db, "SELECT COUNT(*) AS n FROM loans WHERE member_id = ? AND returned_at IS NULL", member_id)["n"]


def borrow(ctx, member_id, copy_id):
    members.get(ctx, member_id)
    copy = copies.get(ctx, copy_id)
    if fines.balance_cents(ctx, member_id) >= ctx.config.block_at_cents:
        raise refused("fines_owed", "Pay what you owe before borrowing more.")
    if count_open(ctx, member_id) >= ctx.config.max_loans:
        raise refused("too_many_loans", f"The limit is {ctx.config.max_loans} loans.")
    if copy["status"] == "on_hold_shelf":
        hold = one(ctx.db, "SELECT * FROM holds WHERE copy_id = ? AND status = 'ready'", copy_id)
        if hold["member_id"] != member_id:
            raise refused("kept_for_someone", "This copy is kept for another member.")
        ctx.db.execute("UPDATE holds SET status = 'collected' WHERE id = ?", (hold["id"],))
    elif copy["status"] != "available":
        raise refused("not_available", "This copy can't be borrowed now.")
    due = ctx.clock.today() + timedelta(days=ctx.config.loan_days)
    copies.set_status(ctx, copy_id, "on_loan")
    return get(ctx, insert(ctx.db, "loans", member_id=member_id, copy_id=copy_id,
                           borrowed_at=stamp(ctx.clock.now()), due_on=due.isoformat()))


def give_back(ctx, id_):
    loan = get(ctx, id_)
    if loan["returned_at"]:
        raise refused("already_returned", "This loan is already closed.")
    ctx.db.execute("UPDATE loans SET returned_at = ? WHERE id = ?", (stamp(ctx.clock.now()), id_))
    fee = fines.late_fee_cents(ctx, loan["due_on"], ctx.clock.today())
    if fee:
        fines.charge(ctx, loan["member_id"], id_, fee)
    holds.shelve(ctx, loan["copy_id"])
    return get(ctx, id_)
