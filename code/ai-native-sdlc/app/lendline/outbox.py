from .clock import stamp
from .db import insert


def send(ctx, member_id, kind, body):
    """Queue a message for the mail service. See docs/policies/privacy.md for what it may say."""
    return insert(ctx.db, "outbox", member_id=member_id, kind=kind, body=body, created_at=stamp(ctx.clock.now()))
