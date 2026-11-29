import base64
import hashlib
import hmac
import json
import os

SECRET_KEY = os.environ["PREFS_SIGNING_KEY"].encode()
ALLOWED_THEMES = {"light", "dark", "contrast"}


def sign(payload: bytes) -> str:
    mac = hmac.new(SECRET_KEY, payload, hashlib.sha256).hexdigest()
    return base64.urlsafe_b64encode(payload).decode() + "." + mac


def encode_prefs(prefs):
    return sign(json.dumps({"v": 1, "prefs": prefs}, sort_keys=True).encode())


def decode_prefs(cookie_value):
    """Restore the user's display preferences from their signed cookie."""
    try:
        b64, mac = cookie_value.rsplit(".", 1)
        payload = base64.urlsafe_b64decode(b64.encode())
    except ValueError:
        return {}
    expected = hmac.new(SECRET_KEY, payload, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(mac, expected):
        return {}
    data = json.loads(payload)
    prefs = data.get("prefs", {}) if isinstance(data, dict) else {}
    if prefs.get("theme") not in ALLOWED_THEMES:
        prefs["theme"] = "light"
    return prefs


if __name__ == "__main__":
    c = encode_prefs({"theme": "dark"})
    print(decode_prefs(c))
