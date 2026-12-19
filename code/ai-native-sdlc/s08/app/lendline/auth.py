"""Who is calling. The gateway in front of Lendline checks credentials and sets one of these headers."""
from dataclasses import dataclass

from .errors import forbidden


@dataclass(frozen=True)
class Caller:
    member_id: int | None = None
    staff_id: str | None = None

    @property
    def is_staff(self):
        return self.staff_id is not None


def caller(request):
    staff = request.headers.get("x-staff-id")
    if staff:
        return Caller(staff_id=staff)
    member = request.headers.get("x-member-id", "")
    if member.isdigit():
        return Caller(member_id=int(member))
    raise forbidden("Sign in first.")


def require_staff(who):
    if not who.is_staff:
        raise forbidden("Only staff can do this.")


def require_self_or_staff(who, member_id):
    if not who.is_staff and who.member_id != member_id:
        raise forbidden()
