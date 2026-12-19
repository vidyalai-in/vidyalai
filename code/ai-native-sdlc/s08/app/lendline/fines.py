from datetime import date

from .clock import stamp
from .db import insert, one, rows
from .errors import bad_request, not_found, refused


def get(ctx, id_):
    fine = one(ctx.db, "SELECT * FROM fines WHERE id = ?", id_)
    if not fine:
        raise not_found("fine", id_)
    return fine


def for_member(ctx, member_id):
    return rows(ctx.db, "SELECT * FROM fines WHERE member_id = ? ORDER BY id", member_id)


def balance_cents(ctx, member_id):
    """What the member owes now."""
    return one(ctx.db, "SELECT COALESCE(SUM(amount_cents - paid_cents), 0) AS owed FROM fines WHERE member_id = ?",
               member_id)["owed"]


def late_fee_cents(ctx, due_on, returned_on):
    days = (returned_on - date.fromisoformat(due_on)).days
    return max(days, 0) * ctx.config.fine_per_day_cents


def charge(ctx, member_id, loan_id, amount_cents):
    return insert(ctx.db, "fines", member_id=member_id, loan_id=loan_id, amount_cents=amount_cents,
                  created_at=stamp(ctx.clock.now()))


def pay(ctx, id_, amount_cents):
    fine = get(ctx, id_)
    if not isinstance(amount_cents, int) or isinstance(amount_cents, bool) or amount_cents <= 0:
        raise bad_request("amount_cents must be a positive integer.")
    if amount_cents > fine["amount_cents"] - fine["paid_cents"]:
        raise refused("too_much", "That is more than is owed on this fine.")
    ctx.db.execute("UPDATE fines SET paid_cents = paid_cents + ? WHERE id = ?", (amount_cents, id_))
    return get(ctx, id_)
