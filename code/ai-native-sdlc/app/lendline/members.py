from .db import insert, one
from .errors import bad_request, not_found


def add(ctx, name, email, card_number):
    if not (name and email and card_number):
        raise bad_request("name, email and card_number are required.")
    id_ = insert(ctx.db, "members", name=name, email=email, card_number=card_number,
                 joined_on=ctx.clock.today().isoformat())
    return get(ctx, id_)


def get(ctx, id_):
    member = one(ctx.db, "SELECT * FROM members WHERE id = ?", id_)
    if not member:
        raise not_found("member", id_)
    return member
