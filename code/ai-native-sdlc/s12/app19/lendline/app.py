import logging
from dataclasses import dataclass

from . import audit, copies, db, fines, holds, jobs, loans, members, reports
from .auth import caller, require_self_or_staff, require_staff
from .catalogue import Catalogue, CatalogueDown
from .clock import Clock
from .config import Config
from .errors import Problem, bad_request
from .web import Response, Router, wsgi

log = logging.getLogger("lendline")
PAGE = 50


@dataclass
class Context:
    """What business functions need: passed as the first argument everywhere."""
    db: object
    clock: Clock
    catalogue: Catalogue
    config: Config


class App:
    def __init__(self, ctx):
        self.ctx = ctx
        self.router = Router()
        routes(self.router, ctx)
        self._wsgi = wsgi(self.handle)

    def __call__(self, environ, start_response):
        return self._wsgi(environ, start_response)

    def handle(self, request):
        handler, params = self.router.match(request.method, request.path)
        if handler is None:
            status, code = (405, "method_not_allowed") if params else (404, "not_found")
            return Response(status, {"error": {"code": code, "message": "No such route."}})
        self.ctx.db.execute("BEGIN")
        try:
            result = handler(request, **params)
            self.ctx.db.execute("COMMIT")
        except Problem as problem:
            self.ctx.db.execute("ROLLBACK")
            return Response(problem.status, {"error": {"code": problem.code, "message": problem.message}})
        except Exception as error:
            self.ctx.db.execute("ROLLBACK")
            log.error("unexpected error: %s %s (%s)", request.method, request.path, brief(error))
            return Response(500, {"error": {"code": "internal", "message": "Something went wrong."}})
        return result if isinstance(result, Response) else Response(200, result)


def brief(error):
    """One line for the log. The full trace goes to the error tracker."""
    return f"{type(error).__name__}: {error}"[:120]


def create_app(db_path=":memory:", clock=None, catalogue=None, config=None):
    return App(Context(db.connect(db_path), clock or Clock(), catalogue or Catalogue(), config or Config()))


def page(items):
    """A page in the standard list shape. Fetch PAGE + 1 items to know whether there are more."""
    more = len(items) > PAGE
    items = items[:PAGE]
    return {"items": items, "next": items[-1]["id"] if more else None}


def after(request):
    value = request.query.get("after", "0")
    if not value.isdigit():
        raise bad_request("after must be a cursor from a previous page.")
    return int(value)


def loan_view(loan):
    return {k: loan[k] for k in ("id", "member_id", "copy_id", "borrowed_at", "due_on", "returned_at")}


def with_titles(ctx, items):
    """Add title and author to loans. Both are null when the catalogue doesn't answer."""
    works = {l["id"]: copies.get(ctx, l["copy_id"])["work_id"] for l in items}
    try:
        known = ctx.catalogue.lookup_many(sorted(set(works.values())))
    except CatalogueDown:
        known = {}
    for loan in items:
        record = known.get(works[loan["id"]], {})
        loan["title"], loan["author"] = record.get("title"), record.get("author")
    return items


def hold_view(hold):
    return {k: hold[k] for k in ("id", "member_id", "work_id", "placed_at", "status", "copy_id", "ready_on")}


def fine_view(fine):
    return {k: fine[k] for k in ("id", "member_id", "loan_id", "amount_cents", "paid_cents", "created_at")}


def routes(router, ctx):
    def add_member(request):
        require_staff(caller(request))
        data = request.json()
        return Response(201, members.add(ctx, data.get("name"), data.get("email"), data.get("card_number")))

    def show_member(request, id):
        require_self_or_staff(caller(request), id)
        return {**members.get(ctx, id), "balance_cents": fines.balance_cents(ctx, id)}

    def add_copy(request):
        require_staff(caller(request))
        return Response(201, copies.add(ctx, request.json().get("work_id")))

    def show_copy(request, id):
        caller(request)
        copy = copies.get(ctx, id)
        try:
            record = ctx.catalogue.lookup(copy["work_id"]) or {}
        except CatalogueDown:
            record = {}
        return {**copy, "title": record.get("title"), "author": record.get("author")}

    def borrow(request):
        who = caller(request)
        data = request.json()
        if not isinstance(data.get("member_id"), int) or not isinstance(data.get("copy_id"), int):
            raise bad_request("member_id and copy_id are required.")
        require_self_or_staff(who, data["member_id"])
        loan = loans.borrow(ctx, data["member_id"], data["copy_id"])
        if who.is_staff:
            audit.record(ctx, who.staff_id, "loan.create", "loan", loan["id"])
        return Response(201, loan_view(loan))

    def show_loan(request, id):
        who = caller(request)
        loan = loans.get(ctx, id)
        require_self_or_staff(who, loan["member_id"])
        return loan_view(loan)

    def member_loans(request, id):
        require_self_or_staff(caller(request), id)
        members.get(ctx, id)
        shown = page([loan_view(l) for l in loans.open_for_member(ctx, id, after(request), PAGE + 1)])
        with_titles(ctx, shown["items"])
        return shown

    def member_history(request, id):
        require_self_or_staff(caller(request), id)
        members.get(ctx, id)
        return page([loan_view(l) for l in loans.history(ctx, id, after(request), PAGE + 1)])

    def return_loan(request, id):
        who = caller(request)
        require_staff(who)
        loan = loans.give_back(ctx, id)
        audit.record(ctx, who.staff_id, "loan.return", "loan", id)
        return loan_view(loan)

    def place_hold(request):
        who = caller(request)
        data = request.json()
        if not isinstance(data.get("member_id"), int):
            raise bad_request("member_id is required.")
        require_self_or_staff(who, data["member_id"])
        hold = holds.place(ctx, data["member_id"], data.get("work_id"))
        if who.is_staff:
            audit.record(ctx, who.staff_id, "hold.create", "hold", hold["id"])
        return Response(201, hold_view(hold))

    def member_holds(request, id):
        require_self_or_staff(caller(request), id)
        members.get(ctx, id)
        return {**page([hold_view(h) for h in holds.for_member(ctx, id)]), "refresh_ms": ctx.config.hold_refresh_ms}

    def cancel_hold(request, id):
        who = caller(request)
        require_self_or_staff(who, holds.get(ctx, id)["member_id"])
        hold = holds.cancel(ctx, id)
        if who.is_staff:
            audit.record(ctx, who.staff_id, "hold.cancel", "hold", id)
        return hold_view(hold)

    def member_fines(request, id):
        require_self_or_staff(caller(request), id)
        members.get(ctx, id)
        return page([fine_view(f) for f in fines.for_member(ctx, id)])

    def pay_fine(request, id):
        who = caller(request)
        require_staff(who)
        fine = fines.pay(ctx, id, request.json().get("amount_cents"))
        audit.record(ctx, who.staff_id, "fine.pay", "fine", id)
        return fine_view(fine)

    def overdue_report(request):
        require_staff(caller(request))
        return page(reports.overdue(ctx, after(request), PAGE + 1))

    def run_job(name):
        def handler(request):
            require_staff(caller(request))
            result = jobs.JOBS[name](ctx)
            log.info("job %s: %s", name, result)
            return result
        return handler

    router.add("POST", "/members", add_member)
    router.add("GET", "/members/{id}", show_member)
    router.add("GET", "/members/{id}/loans", member_loans)
    router.add("GET", "/members/{id}/history", member_history)
    router.add("GET", "/members/{id}/holds", member_holds)
    router.add("GET", "/members/{id}/fines", member_fines)
    router.add("POST", "/copies", add_copy)
    router.add("GET", "/copies/{id}", show_copy)
    router.add("POST", "/loans", borrow)
    router.add("GET", "/loans/{id}", show_loan)
    router.add("POST", "/loans/{id}/return", return_loan)
    router.add("POST", "/holds", place_hold)
    router.add("DELETE", "/holds/{id}", cancel_hold)
    router.add("POST", "/fines/{id}/pay", pay_fine)
    router.add("GET", "/reports/overdue", overdue_report)
    for name in jobs.JOBS:
        router.add("POST", f"/jobs/{name}", run_job(name))
