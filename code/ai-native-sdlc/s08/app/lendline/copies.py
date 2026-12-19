from .db import insert, one
from .errors import bad_request, not_found


def add(ctx, work_id):
    if not work_id:
        raise bad_request("work_id is required.")
    return get(ctx, insert(ctx.db, "copies", work_id=work_id))


def get(ctx, id_):
    copy = one(ctx.db, "SELECT * FROM copies WHERE id = ?", id_)
    if not copy:
        raise not_found("copy", id_)
    return copy


def set_status(ctx, id_, status):
    ctx.db.execute("UPDATE copies SET status = ? WHERE id = ?", (status, id_))
