"""For a repo where almost every PR is opened by a bot, add details for ALL merged PRs by people (a census, not a sample).
Usage: python3 s02_supplement.py OWNER/REPO prdata"""
import hashlib, hmac, json, os, pathlib, re, sys
import s02_collect as C
repo, out = sys.argv[1], pathlib.Path(sys.argv[2]); name = repo.split("/")[1]; salt = (out / ".salt").read_text().encode()
def who(u):
    if not u: return None, "ghost"
    l = u["login"].lower().removesuffix("[bot]")
    kind = "agent" if l in C.AGENTS and u["__typename"] == "Bot" or l == "copilot" else "bot" if u["__typename"] == "Bot" or u["login"].endswith("[bot]") or re.search(r"(^|[-_])bot$", l) else "human"
    return hmac.new(salt, (repo + l).encode(), hashlib.sha256).hexdigest()[:10], kind
prs = {p["number"]: p for p in json.loads((out / f"{name}.prs.json").read_text())["prs"]}; f = out / f"{name}.detail.json"; d = json.loads(f.read_text())
have = {p["number"] for p in d["prs"]}; need = sorted(n for n, p in prs.items() if p["mergedAt"] and p["author_kind"] == "human" and n not in have)
new = C.detail(repo, need, prs, who); assert sorted(x["number"] for x in new) == need
d["prs"] += new; d["meta"]["supplement"] = dict(added=len(new), why="all merged PRs by people", cost=C.COST)
t = f.with_suffix(".tmp"); t.write_text(json.dumps(d)); os.replace(t, f); print(json.dumps(d["meta"]))
