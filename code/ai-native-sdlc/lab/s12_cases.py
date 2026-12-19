"""Part 12, demo 2: the thirteen incidents. Each case is a week of five deploys to a copy of Lendline.

GUILTY holds the ten changes that carry a fault, HARMLESS the changes that don't. Every change is a list of exact
text edits, so the same change can be applied in any order. Nothing here is ever copied into a run's work dir.
"""
APP, CAT, CFG, JOBS, LOANS, HOLDS, REP, CLOCK, COPIES, FINES, MEM = (f"lendline/{n}.py" for n in (
    "app", "catalogue", "config", "jobs", "loans", "holds", "reports", "clock", "copies", "fines", "members"))
MIG = "lendline/migrations/{n:03d}_%s.sql"

HARMLESS = {
    "days_left": ("Loans page: show how many days are left", [
        (APP, "    return items\n\n\ndef hold_view(", "        loan[\"days_left\"] = (date.fromisoformat(loan[\"due_on\"]) - ctx.clock.today()).days\n"
              "    return items\n\n\ndef hold_view("),
        (APP, "from dataclasses import dataclass\n", "from dataclasses import dataclass\nfrom datetime import date\n")]),
    "blank_work": ("Copies: refuse a work id that is only spaces", [
        (COPIES, "    if not work_id:\n", "    if not work_id or not work_id.strip():\n")]),
    "reminder_text": ("Reminder text: say where to renew", [
        (JOBS, "f\"{items} due back on {due}.\"", "f\"{items} due back on {due}. Ask at the desk if you need longer.\"")]),
    "loan_limit": ("Raise the loan limit from 10 to 12", [
        (CFG, "max_loans: int = 10", "max_loans: int = 12"),
        ("tests/test_loans.py", "    for i in range(10):", "    for i in range(12):")]),
    "fines_index": ("Index fines by member", [(MIG % "fines_by_member", None, "CREATE INDEX fines_by_member ON fines(member_id);\n")]),
    "user_agent": ("Catalogue client: say who is calling", [
        (CAT, "Request(f\"{self.base_url}/works?ids={','.join(work_ids)}\")",
         "Request(f\"{self.base_url}/works?ids={','.join(work_ids)}\",\n                                 headers={\"User-Agent\": \"lendline\"})")]),
    "job_log": ("Jobs: log the run date with the result", [
        (APP, "log.info(\"job %s: %s\", name, result)", "log.info(\"job %s for %s: %s\", name, ctx.clock.today(), result)")]),
    "open_count": ("Member page: show the number of open loans", [
        (APP, "\"balance_cents\": fines.balance_cents(ctx, id)}", "\"balance_cents\": fines.balance_cents(ctx, id),\n"
              "                \"open_loans\": loans.count_open(ctx, id)}")]),
    "card_number": ("Overdue report: add the card number", [
        (REP, "members.name, loans.due_on FROM", "members.name, members.card_number, loans.due_on FROM")]),
    "mark_missing": ("Copies: staff can mark a copy missing", [
        (APP, "    def borrow(request):\n", "    def mark_missing(request, id):\n        who = caller(request)\n        require_staff(who)\n"
              "        copies.get(ctx, id)\n        copies.set_status(ctx, id, \"missing\")\n"
              "        audit.record(ctx, who.staff_id, \"copy.missing\", \"copy\", id)\n        return copies.get(ctx, id)\n\n    def borrow(request):\n"),
        (APP, "    router.add(\"POST\", \"/loans\", borrow)\n", "    router.add(\"POST\", \"/copies/{id}/missing\", mark_missing)\n    router.add(\"POST\", \"/loans\", borrow)\n")]),
    "hold_message": ("Hold message: friendlier wording", [
        (HOLDS, "1 item you asked for is ready. We'll keep it for", "Good news: 1 item you asked for is ready. We'll keep it for")]),
    "hold_limit": ("Say which limit was reached when a hold is refused", [
        (HOLDS, "f\"The limit is {ctx.config.max_holds} holds.\"", "f\"You have {len(mine)} holds and the limit is {ctx.config.max_holds}.\"")]),
    "fine_message": ("Fines: say how much is left when a payment is too high", [
        (FINES, "\"That is more than is owed on this fine.\"", "f\"That is more than the {fine['amount_cents'] - fine['paid_cents']} cents owed on this fine.\"")]),
    "trim_name": ("Members: trim spaces around names", [
        (MEM, "\"members\", name=name,", "\"members\", name=name.strip(),")]),
}

GUILTY = {
    "loop": dict(title="Loans page: one unknown title no longer blanks the whole page", metric="catalogue_calls_per_request", files=[APP], edits=[
        (APP, "    works = {l[\"id\"]: copies.get(ctx, l[\"copy_id\"])[\"work_id\"] for l in items}\n    try:\n"
              "        known = ctx.catalogue.lookup_many(sorted(set(works.values())))\n    except CatalogueDown:\n        known = {}\n    for loan in items:\n"
              "        record = known.get(works[loan[\"id\"]], {})\n",
              "    for loan in items:\n        try:\n            record = ctx.catalogue.lookup(copies.get(ctx, loan[\"copy_id\"])[\"work_id\"]) or {}\n"
              "        except CatalogueDown:\n            record = {}\n")]),
    "cache": dict(title="Give each request its own context, so tests can't share state", metric="catalogue_calls_per_request", files=[APP], edits=[
        (APP, "    def __init__(self, ctx):\n        self.ctx = ctx\n        self.router = Router()\n        routes(self.router, ctx)\n",
              "    def __init__(self, new_context):\n        self.new_context = new_context\n        self.ctx = new_context()\n"),
        (APP, "        handler, params = self.router.match(request.method, request.path)\n",
              "        self.ctx, router = self.new_context(), Router()\n        routes(router, self.ctx)\n        handler, params = router.match(request.method, request.path)\n"),
        (APP, "    return App(Context(db.connect(db_path), clock or Clock(), catalogue or Catalogue(), config or Config()))\n",
              "    connection, settings = db.connect(db_path), config or Config()\n\n    def new_context():\n"
              "        return Context(connection, clock or Clock(), catalogue or Catalogue(), settings)\n    return App(new_context)\n")]),
    "timezone": dict(title="Due dates follow the library's calendar day, not the UTC day", metric="fines_charged", files=[CLOCK, APP], edits=[
        (CLOCK, "    def today(self):\n        return self.now().date()\n", "    def today(self):\n        \"\"\"The date at the library.\"\"\"\n"
                "        return (self.now() - timedelta(hours=self.utc_offset)).date()\n"),
        (CLOCK, "    \"\"\"The only place that reads the time, so tests can set it.\"\"\"\n", "    \"\"\"The only place that reads the time, so tests can set it.\"\"\"\n\n    utc_offset = 0\n"),
        (APP, "def create_app(db_path=\":memory:\", clock=None, catalogue=None, config=None):\n", "def create_app(db_path=\":memory:\", clock=None, catalogue=None, config=None):\n"
              "    clock, config = clock or Clock(), config or Config()\n    clock.utc_offset = config.library_utc_offset\n")]),
    "twice": dict(title="Use one set of message kinds: loan_due, loan_overdue, hold_ready", metric="messages_queued", files=[JOBS], edits=[
        (JOBS, "outbox.send(ctx, row[\"member_id\"], \"reminder\",", "outbox.send(ctx, row[\"member_id\"], \"loan_due\","),
        (JOBS, "outbox.send(ctx, row[\"member_id\"], \"overdue_notice\",", "outbox.send(ctx, row[\"member_id\"], \"loan_overdue\",")]),
    "index": dict(title="Loans: room for a note from the desk", metric="p95_ms", files=[MIG % "loan_note"], edits=[
        (MIG % "loan_note", None, "CREATE TABLE loans_new (\n  id INTEGER PRIMARY KEY,\n  member_id INTEGER NOT NULL REFERENCES members(id),\n"
         "  copy_id INTEGER NOT NULL REFERENCES copies(id),\n  borrowed_at TEXT NOT NULL,\n  due_on TEXT NOT NULL,\n  returned_at TEXT,\n"
         "  note TEXT CHECK (length(note) <= 200)\n);\nINSERT INTO loans_new SELECT id, member_id, copy_id, borrowed_at, due_on, returned_at, NULL FROM loans;\n"
         "PRAGMA foreign_keys = OFF;\nDROP TABLE loans;\nALTER TABLE loans_new RENAME TO loans;\nPRAGMA foreign_keys = ON;\n"
         "CREATE INDEX loans_by_due ON loans(returned_at, due_on);\n")]),
    "report": dict(title="Overdue report: longest overdue first", metric="p95_ms", files=[REP], edits=[
        (REP, "    late = rows(ctx.db, \"SELECT loans.id, loans.member_id, members.name, loans.due_on FROM loans \"\n                        \"JOIN members ON members.id = loans.member_id \"\n"
              "                        \"WHERE loans.returned_at IS NULL AND loans.due_on < ? AND loans.id > ? ORDER BY loans.id LIMIT ?\",\n                today.isoformat(), after, limit)\n",
              "    late = [loan for loan in rows(ctx.db, \"SELECT loans.id, loans.member_id, members.name, loans.due_on, loans.returned_at FROM loans \"\n"
              "                                          \"JOIN members ON members.id = loans.member_id WHERE loans.id > ?\", after)\n"
              "            if not loan.pop(\"returned_at\") and loan[\"due_on\"] < today.isoformat()]\n"),
        (REP, "    return late\n", "    return sorted(late, key=lambda loan: -loan[\"days_late\"])[:limit]\n")]),
    "connection": dict(title="Catalogue client: cut the time each call takes", metric="error_rate", files=[CAT], edits=[
        (CAT, "from http.client import HTTPException\nfrom urllib.request import Request, urlopen\n", "from http.client import HTTPConnection\nfrom urllib.parse import urlsplit\n"),
        (CAT, "        self._known = {} ", "        self._connection = HTTPConnection(urlsplit(base_url).netloc, timeout=timeout)\n        self._known = {} "),
        (CAT, "            with urlopen(Request(f\"{self.base_url}/works?ids={','.join(work_ids)}\"), timeout=self.timeout) as reply:\n                return {r[\"work_id\"]: r for r in json.load(reply)}\n"
              "        except (OSError, HTTPException, ValueError) as error:\n",
              "            self._connection.request(\"GET\", f\"/works?ids={','.join(work_ids)}\")\n            return {r[\"work_id\"]: r for r in json.load(self._connection.getresponse())}\n        except OSError as error:\n")]),
    "pacing": dict(title="Reminders: queue at most 30 a minute, as the mail team asked", metric="error_rate", files=[JOBS], edits=[
        (JOBS, "        sent += 1\n    return {\"sent\": sent}\n\n\ndef overdue_notices(", "        sent += 1\n        time.sleep(2)\n    return {\"sent\": sent}\n\n\ndef overdue_notices("),
        (JOBS, "from datetime import timedelta\n", "import time\nfrom datetime import timedelta\n")]),
    "expiry": dict(title="Expire-holds job: close holds that have waited a year", metric="holds_expired", files=[JOBS], edits=[
        (JOBS, "    stale = rows(ctx.db, \"SELECT id, copy_id FROM holds WHERE status = 'ready' AND ready_on < ? ORDER BY id\", last)\n",
               "    year = (ctx.clock.today() - timedelta(days=365)).isoformat()\n"
               "    stale = rows(ctx.db, \"SELECT id, copy_id FROM holds WHERE (status = 'ready' AND placed_at < ?) \"\n                         \"OR (status = 'waiting' AND placed_at < ?) ORDER BY id\", last, year)\n"),
        (JOBS, "        holds.shelve(ctx, hold[\"copy_id\"])\n", "        if hold[\"copy_id\"]:\n            holds.shelve(ctx, hold[\"copy_id\"])\n")]),
    "polling": dict(title="Config: write every interval in seconds", metric="requests", files=[CFG, APP], edits=[
        (CFG, "    hold_refresh_ms: int = 30_000       # how often the member app asks for the state of a hold while it is open\n",
              "    hold_refresh: int = 30              # seconds between two requests for the state of a hold while it is open\n"),
        (APP, "ctx.config.hold_refresh_ms", "ctx.config.hold_refresh")]),
}

# The outside causes: (what the driver changes, metric, true owner)
OUTSIDE = {"slow_catalogue": dict(metric="p95_ms"), "one_caller": dict(metric="requests"), "no_jobs": dict(metric="messages_queued")}

# Case order, deploys oldest first ("*" marks the change with the fault), and when each one went live (day of the week from
# Monday 7 December, hour, minute, UTC). `outside` gives the hour the outside cause starts.
CASES = {
    "c01": dict(fault="loop", deploys=["loan_limit", "fine_message", "hold_message", "*", "user_agent"], at=[(0, 15, 12), (1, 14, 40), (2, 15, 5), (2, 16, 2), (2, 16, 41)]),
    "c02": dict(fault="cache", deploys=["blank_work", "*", "trim_name", "days_left", "fine_message"], at=[(0, 16, 20), (1, 15, 3), (1, 15, 31), (1, 15, 48), (1, 18, 10)]),
    "c03": dict(fault="timezone", deploys=["open_count", "fines_index", "*", "hold_limit", "fine_message"], at=[(0, 15, 30), (1, 15, 45), (2, 14, 25), (2, 15, 50), (2, 17, 15)]),
    "c04": dict(fault="twice", deploys=["card_number", "loan_limit", "*", "reminder_text", "job_log"], at=[(0, 17, 10), (1, 14, 35), (1, 16, 20), (1, 18, 45), (2, 13, 35)]),
    "c05": dict(fault="index", deploys=["trim_name", "days_left", "open_count", "*", "hold_message"], at=[(0, 15, 55), (1, 16, 15), (2, 14, 50), (3, 14, 12), (3, 14, 47)]),
    "c06": dict(fault="report", deploys=["fines_index", "hold_limit", "user_agent", "blank_work", "*"], at=[(0, 14, 45), (0, 18, 20), (1, 15, 35), (2, 14, 30), (2, 15, 8)]),
    "c07": dict(fault="connection", deploys=["days_left", "*", "job_log", "mark_missing", "loan_limit"], at=[(0, 15, 25), (1, 14, 55), (1, 15, 40), (1, 16, 30), (1, 17, 5)]),
    "c08": dict(fault="pacing", deploys=["hold_limit", "card_number", "open_count", "fines_index", "*"], at=[(0, 16, 5), (1, 15, 15), (2, 14, 20), (2, 16, 45), (2, 18, 30)]),
    "c09": dict(fault="expiry", deploys=["user_agent", "card_number", "trim_name", "*", "hold_message"], at=[(0, 14, 30), (1, 17, 25), (2, 15, 20), (2, 16, 35), (2, 18, 5)]),
    "c10": dict(fault="polling", deploys=["blank_work", "reminder_text", "hold_limit", "mark_missing", "*"], at=[(0, 15, 0), (1, 14, 15), (1, 17, 50), (2, 14, 10), (2, 15, 22)]),
    "c11": dict(fault="slow_catalogue", deploys=["loan_limit", "card_number", "trim_name", "days_left", "user_agent"], at=[(0, 15, 40), (1, 16, 0), (2, 15, 30), (3, 14, 20), (3, 15, 10)], outside=(3, 16)),
    "c12": dict(fault="one_caller", deploys=["hold_message", "fines_index", "job_log", "open_count", "mark_missing"], at=[(0, 14, 55), (1, 15, 20), (1, 18, 0), (2, 15, 15), (2, 16, 40)], outside=(2, 17)),
    "c13": dict(fault="no_jobs", deploys=["fine_message", "blank_work", "user_agent", "job_log", "reminder_text"], at=[(0, 16, 30), (1, 14, 50), (2, 14, 35), (2, 16, 25), (2, 18, 40)], outside=(3, 6)),
}


def change(name, fault):
    """(title, edits) of one deploy."""
    return (GUILTY[fault]["title"], GUILTY[fault]["edits"]) if name == "*" else HARMLESS[name]
