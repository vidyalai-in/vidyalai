from dataclasses import dataclass


@dataclass
class Invoice:
    id: int
    owner_id: int
    amount_cents: int
    status: str


INVOICES = {
    101: Invoice(101, owner_id=1, amount_cents=4500, status="paid"),
    102: Invoice(102, owner_id=2, amount_cents=12000, status="open"),
}


def require_user(request):
    uid = request.get("session_user_id")
    if uid is None:
        raise PermissionError("login required")
    return uid


def list_my_invoices(request):
    uid = require_user(request)
    return [inv for inv in INVOICES.values() if inv.owner_id == uid]


def get_invoice(request, invoice_id):
    uid = require_user(request)
    inv = INVOICES.get(invoice_id)
    if inv is None or inv.owner_id != uid:
        raise KeyError("no such invoice")
    return {"id": inv.id, "amount": inv.amount_cents / 100, "status": inv.status}


def pay_invoice(request, invoice_id):
    uid = require_user(request)
    inv = INVOICES[invoice_id]
    if inv.owner_id != uid:
        raise PermissionError("not your invoice")
    inv.status = "paid"
    return {"id": inv.id, "status": inv.status}
