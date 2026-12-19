from .clock import stamp
from .db import insert


def record(ctx, staff_id, action, entity, entity_id, reason=None):
    """Write one audit entry. See docs/policies/audit.md for when."""
    return insert(ctx.db, "audit_log", staff_id=staff_id, action=action, entity=entity,
                  entity_id=entity_id, reason=reason, at=stamp(ctx.clock.now()))
