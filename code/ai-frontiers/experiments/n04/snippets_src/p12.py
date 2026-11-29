import hashlib
import secrets
import time

USERS = {"u1": {"email": "ann@example.com", "pw_hash": ""}}
RESET_TOKENS = {}  # token -> (user_id, expires_at)


def hash_password(pw, salt=None):
    salt = salt or secrets.token_hex(8)
    digest = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 200_000).hex()
    return f"{salt}${digest}"


def start_reset(user_id):
    token = secrets.token_urlsafe(32)
    RESET_TOKENS[token] = (user_id, time.time() + 900)
    return token  # emailed to the user


def finish_reset(form):
    """POST /reset with fields: user_id, token, new_password."""
    token = form["token"]
    entry = RESET_TOKENS.get(token)
    if entry is None or entry[1] < time.time():
        return 400, "invalid or expired token"
    user_id = form["user_id"]  #@BUG
    if user_id not in USERS:
        return 404, "no such user"
    USERS[user_id]["pw_hash"] = hash_password(form["new_password"])  #@BUG
    del RESET_TOKENS[token]
    return 200, "password updated"
