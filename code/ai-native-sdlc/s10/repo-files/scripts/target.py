"""Stands in for the production host. It releases nothing real: it prints what it would accept.

The caller hands over an identity token signed by GitHub. The host trusts the signature and the
claims inside, and ignores everything the caller says about itself.
Usage: target.py <environment> <commit>   (token in DEPLOY_TOKEN, or asked from GitHub inside a job)
"""
import base64, hashlib, json, os, sys, time, urllib.request

ISSUER = "https://token.actions.githubusercontent.com"
REPOSITORY_ID = "<your repository id>"     # the id, not the name: a name can be taken over
SHA256 = bytes.fromhex("3031300d060960864801650304020105000420")   # ASN.1 prefix, RFC 8017


def fetch(url, **headers):
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as r:
        return json.load(r)


def token():
    if "DEPLOY_TOKEN" in os.environ:
        return os.environ["DEPLOY_TOKEN"]
    url = os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL")
    if not url:
        raise ValueError("no identity token")
    auth = "bearer " + os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]
    return fetch(url + "&audience=lendline-production", Authorization=auth)["value"]


def b64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def verified_claims(jwt):
    head, body, sig = jwt.split(".")
    header = json.loads(b64(head))
    if header["alg"] != "RS256":
        raise ValueError("wrong algorithm")
    key = next((k for k in fetch(ISSUER + "/.well-known/jwks")["keys"] if k["kid"] == header["kid"]), None)
    if key is None:
        raise ValueError("not signed by a GitHub key")
    n, e = (int.from_bytes(b64(key[f])) for f in "ne")
    size = (n.bit_length() + 7) // 8
    got = pow(int.from_bytes(b64(sig)), e, n).to_bytes(size)
    digest = SHA256 + hashlib.sha256(f"{head}.{body}".encode()).digest()
    if got != b"\x00\x01" + b"\xff" * (size - len(digest) - 3) + b"\x00" + digest:
        raise ValueError("bad signature")
    return json.loads(b64(body))


def check(claims, environment, commit):
    want = {"iss": ISSUER, "aud": "lendline-production", "repository_id": REPOSITORY_ID,
            "environment": environment, "ref": "refs/heads/main", "sha": commit}
    wrong = [f"{k} is {claims.get(k)!r}" for k, v in want.items() if claims.get(k) != v]
    if not claims["nbf"] <= time.time() + 60 or time.time() > claims["exp"]:
        wrong.append("token expired")
    return wrong


if __name__ == "__main__":
    try:
        wrong = check(verified_claims(token()), *sys.argv[1:3])
    except Exception as problem:     # anything unexpected is a refusal
        wrong = [f"{type(problem).__name__}: {problem}"]
    if wrong:
        sys.exit("target check: refused, " + "; ".join(wrong))
    print(f"target check: accepted, {sys.argv[2][:7]} is live in {sys.argv[1]}")
