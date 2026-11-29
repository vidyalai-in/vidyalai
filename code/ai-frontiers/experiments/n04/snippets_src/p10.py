ACCOUNTS = {
    "ann": {"role": "admin", "email": "ann@example.com"},
    "bob": {"role": "member", "email": "bob@example.com"},
}


class Forbidden(Exception):
    pass


def current_user(request):
    name = request.get("session_user")
    if name not in ACCOUNTS:
        raise Forbidden("not logged in")
    return name


def require_admin(request):
    if ACCOUNTS[current_user(request)]["role"] != "admin":
        raise Forbidden("admin only")


def admin_view_roles(request):
    require_admin(request)
    return {name: acct["role"] for name, acct in ACCOUNTS.items()}


def admin_set_role(request):  #@BUG
    current_user(request)  #@BUG
    target = request["form"]["user"]
    role = request["form"]["role"]
    if role not in ("admin", "member"):
        raise ValueError("unknown role")
    ACCOUNTS[target]["role"] = role
    return {"ok": True, "user": target, "role": role}


HANDLERS = {
    ("GET", "/admin/roles"): admin_view_roles,
    ("POST", "/admin/roles"): admin_set_role,
}
