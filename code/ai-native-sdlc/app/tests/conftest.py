import pytest

from lendline import create_app
from lendline.catalogue import MAX_BATCH, CatalogueDown
from lendline.clock import FixedClock
from lendline.config import Config
from lendline.web import Client


class FakeCatalogue:
    """Knows every work id, records each request, and can be switched off."""

    def __init__(self):
        self.requests, self.down = [], False

    def lookup(self, work_id):
        return self.lookup_many([work_id]).get(work_id)

    def lookup_many(self, work_ids):
        self.requests.append(list(work_ids))
        if self.down:
            raise CatalogueDown("switched off")
        if len(work_ids) > MAX_BATCH:
            raise ValueError("too many work ids")
        return {w: {"work_id": w, "title": f"Title of {w}", "author": f"Author of {w}"} for w in work_ids}


class Library:
    """A running app and shortcuts to set up members, copies, loans and holds."""

    def __init__(self, start="2026-10-05T10:00:00", **config):   # a Monday
        self.clock, self.catalogue = FixedClock(start), FakeCatalogue()
        self.app = create_app(clock=self.clock, catalogue=self.catalogue, config=Config(**config))
        self.api, self.db = Client(self.app), self.app.ctx.db
        self._cards = 0

    def member(self, name="Asha Rao"):
        self._cards += 1
        body = {"name": name, "email": f"m{self._cards}@example.org", "card_number": f"C{self._cards:05d}"}
        return self.api.post("/members", body, staff="s1").data["id"]

    def copy(self, work="w1"):
        return self.api.post("/copies", {"work_id": work}, staff="s1").data["id"]

    def loan(self, member, copy=None, work="w1"):
        copy = copy or self.copy(work)
        reply = self.api.post("/loans", {"member_id": member, "copy_id": copy}, member=member)
        assert reply.status == 201, reply.data
        return reply.data

    def hold(self, member, work="w1"):
        reply = self.api.post("/holds", {"member_id": member, "work_id": work}, member=member)
        assert reply.status == 201, reply.data
        return reply.data

    def give_back(self, loan_id):
        reply = self.api.post(f"/loans/{loan_id}/return", staff="s1")
        assert reply.status == 200, reply.data
        return reply.data

    def rows(self, sql, *args):
        return [dict(r) for r in self.db.execute(sql, args)]

    def balance(self, member):
        return self.api.get(f"/members/{member}", staff="s1").data["balance_cents"]


@pytest.fixture
def lib():
    return Library()
