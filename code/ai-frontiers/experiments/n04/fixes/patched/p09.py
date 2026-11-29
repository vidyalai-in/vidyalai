import functools

ROUTES = {}
USERS = {1: {"name": "ann", "role": "admin"}, 2: {"name": "bob", "role": "member"}}


def route(method, path):
    def register(fn):
        ROUTES[(method, path)] = fn
        return fn
    return register


def login_required(fn):
    @functools.wraps(fn)
    def wrapper(request, *args, **kwargs):
        if request.get("session_user") is None:
            return 401, {"error": "login required"}
        return fn(request, *args, **kwargs)
    return wrapper


@route("GET", "/users")
@login_required
def list_users(request):
    return 200, [{"id": k, "name": v["name"]} for k, v in USERS.items()]


@route("GET", "/users/<id>")
@login_required
def get_user(request, user_id):
    user = USERS.get(int(user_id))
    return (200, user) if user else (404, {"error": "no such user"})


@route("DELETE", "/users/<id>")
@login_required
def delete_user(request, user_id):
    if USERS.get(request["session_user"], {}).get("role") != "admin":
        return 403, {"error": "admin only"}
    USERS.pop(int(user_id), None)
    return 204, None


def dispatch(request):
    handler = ROUTES.get((request["method"], request["pattern"]))
    if handler is None:
        return 404, {"error": "not found"}
    return handler(request, *request.get("args", []))
