import base64
import hashlib
import pickle
import time

COOKIE_NAME = "prefs"


def encode_prefs(prefs):
    raw = pickle.dumps({"v": 1, "saved": time.time(), "prefs": prefs})
    return base64.urlsafe_b64encode(raw).decode()


def decode_prefs(cookie_value):
    """Restore the user's display preferences from their cookie."""
    try:
        raw = base64.urlsafe_b64decode(cookie_value.encode())
        data = pickle.loads(raw)  #@BUG
    except Exception:
        return {}
    if data.get("v") != 1:
        return {}
    return data.get("prefs", {})


def prefs_etag(prefs):
    return hashlib.sha256(repr(sorted(prefs.items())).encode()).hexdigest()[:16]


def handle_request(request):
    prefs = decode_prefs(request["cookies"].get(COOKIE_NAME, ""))
    theme = prefs.get("theme", "light")
    return {"theme": theme, "etag": prefs_etag(prefs)}
