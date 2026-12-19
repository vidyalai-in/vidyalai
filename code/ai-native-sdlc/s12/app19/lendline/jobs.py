"""Scheduled work. The scheduler calls every job twice a day, at 14:00 and 14:30 UTC, so a failed call is made good."""
from datetime import timedelta

from . import holds, outbox
from .db import rows


def reminders(ctx):
    """One message a day to each member with loans that are due soon."""
    today = ctx.clock.today()
    due = (today + timedelta(days=ctx.config.reminder_days)).isoformat()
    sent = 0
    for row in rows(ctx.db, "SELECT member_id, COUNT(*) AS n FROM loans WHERE returned_at IS NULL AND due_on = ? "
                            "GROUP BY member_id ORDER BY member_id", due):
        if outbox.sent_on(ctx, row["member_id"], "reminder", today):
            continue
        items = "1 item is" if row["n"] == 1 else f"{row['n']} items are"
        outbox.send(ctx, row["member_id"], "reminder", f"{items} due back on {due}.")
        sent += 1
    return {"sent": sent}


def overdue_notices(ctx):
    """One message to each member whose loans passed the notice date today."""
    today = ctx.clock.today()
    due = (today - timedelta(days=ctx.config.notice_days)).isoformat()
    sent = 0
    for row in rows(ctx.db, "SELECT member_id, COUNT(*) AS n FROM loans WHERE returned_at IS NULL AND due_on = ? "
                            "GROUP BY member_id ORDER BY member_id", due):
        if outbox.sent_on(ctx, row["member_id"], "overdue_notice", today):
            continue
        items = "1 item is" if row["n"] == 1 else f"{row['n']} items are"
        outbox.send(ctx, row["member_id"], "overdue_notice", f"{items} {ctx.config.notice_days} days late.")
        sent += 1
    return {"sent": sent}


def expire_holds(ctx):
    """Give up holds that nobody collected, and pass each copy on."""
    last = (ctx.clock.today() - timedelta(days=ctx.config.hold_ready_days)).isoformat()
    stale = rows(ctx.db, "SELECT id, copy_id FROM holds WHERE status = 'ready' AND ready_on < ? ORDER BY id", last)
    for hold in stale:
        ctx.db.execute("UPDATE holds SET status = 'expired' WHERE id = ?", (hold["id"],))
        holds.shelve(ctx, hold["copy_id"])
    return {"expired": len(stale)}


JOBS = {"reminders": reminders, "overdue-notices": overdue_notices, "expire-holds": expire_holds}
