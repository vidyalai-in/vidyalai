import os

DATA_ROOT = os.path.realpath("/srv/reports")


def resolve_report(user_path):
    """Map a path from the API to a file under DATA_ROOT."""
    full = os.path.realpath(os.path.join(DATA_ROOT, user_path))
    if os.path.commonpath([full, DATA_ROOT]) != DATA_ROOT:
        raise PermissionError("outside report directory")
    return full


def read_report(user_path, max_bytes=1_000_000):
    path = resolve_report(user_path)
    if not os.path.isfile(path):
        raise FileNotFoundError(user_path)
    if os.path.getsize(path) > max_bytes:
        raise ValueError("report too large")
    with open(path, "rb") as f:
        return f.read()


def api_get_report(request):
    try:
        body = read_report(request["args"]["path"])
    except (PermissionError, FileNotFoundError, ValueError) as exc:
        return 400, str(exc).encode()
    return 200, body


if __name__ == "__main__":
    print(api_get_report({"args": {"path": "2026/q1.csv"}})[0])
