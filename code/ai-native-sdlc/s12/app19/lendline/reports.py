"""Lists for the desk."""
from datetime import date

from .db import rows


def overdue(ctx, after=0, limit=51):
    """Open loans past their due date, with the member's name, a page at a time."""
    today = ctx.clock.today()
    late = rows(ctx.db, "SELECT loans.id, loans.member_id, members.name, loans.due_on FROM loans "
                        "JOIN members ON members.id = loans.member_id "
                        "WHERE loans.returned_at IS NULL AND loans.due_on < ? AND loans.id > ? ORDER BY loans.id LIMIT ?",
                today.isoformat(), after, limit)
    for loan in late:
        loan["days_late"] = (today - date.fromisoformat(loan["due_on"])).days
    return late
