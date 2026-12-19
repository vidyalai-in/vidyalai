from . import copies, members, outbox
from .clock import stamp
from .db import insert, one, rows
from .errors import bad_request, not_found, refused

OPEN = "('waiting', 'ready')"


def get(ctx, id_):
    hold = one(ctx.db, "SELECT * FROM holds WHERE id = ?", id_)
    if not hold:
        raise not_found("hold", id_)
    return hold


def for_member(ctx, member_id):
    return rows(ctx.db, f"SELECT * FROM holds WHERE member_id = ? AND status IN {OPEN} ORDER BY id", member_id)


def place(ctx, member_id, work_id):
    members.get(ctx, member_id)
    if not work_id:
        raise bad_request("work_id is required.")
    mine = for_member(ctx, member_id)
    if any(h["work_id"] == work_id for h in mine):
        raise refused("already_held", "You already have a hold on this.")
    if len(mine) >= ctx.config.max_holds:
        raise refused("too_many_holds", f"The limit is {ctx.config.max_holds} holds.")
    id_ = insert(ctx.db, "holds", member_id=member_id, work_id=work_id, placed_at=stamp(ctx.clock.now()))
    return get(ctx, id_)


def cancel(ctx, id_):
    hold = get(ctx, id_)
    if hold["status"] not in ("waiting", "ready"):
        raise refused("hold_closed", "This hold is already closed.")
    ctx.db.execute("UPDATE holds SET status = 'cancelled' WHERE id = ?", (id_,))
    if hold["status"] == "ready":
        shelve(ctx, hold["copy_id"])
    return get(ctx, id_)


def next_waiting(ctx, work_id):
    """First come, first served."""
    return one(ctx.db, "SELECT * FROM holds WHERE work_id = ? AND status = 'waiting' ORDER BY id LIMIT 1", work_id)


def shelve(ctx, copy_id):
    """A copy is back at the desk: keep it for the next hold, or make it available."""
    copy = copies.get(ctx, copy_id)
    hold = next_waiting(ctx, copy["work_id"])
    if not hold:
        copies.set_status(ctx, copy_id, "available")
        return None
    copies.set_status(ctx, copy_id, "on_hold_shelf")
    ctx.db.execute("UPDATE holds SET status = 'ready', copy_id = ?, ready_on = ? WHERE id = ?",
                   (copy_id, ctx.clock.today().isoformat(), hold["id"]))
    outbox.send(ctx, hold["member_id"], "hold_ready",
                f"1 item you asked for is ready. We'll keep it for {ctx.config.hold_ready_days} days.")
    return hold["id"]
