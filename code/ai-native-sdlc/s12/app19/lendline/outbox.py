from .clock import stamp
from .db import insert, one


def send(ctx, member_id, kind, body):
    """Queue a message for the mail service. See docs/policies/privacy.md for what it may say."""
    return insert(ctx.db, "outbox", member_id=member_id, kind=kind, body=body, created_at=stamp(ctx.clock.now()))


def sent_on(ctx, member_id, kind, day):
    """Whether a message of this kind was already queued for the member on that day."""
    return one(ctx.db, "SELECT 1 AS yes FROM outbox WHERE member_id = ? AND kind = ? AND created_at >= ? LIMIT 1",
               member_id, kind, day.isoformat()) is not None
