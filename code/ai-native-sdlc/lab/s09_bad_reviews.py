"""Added after the plan: were the bad pull requests approved by a person other than the author before merge? Read-only; writes counts only."""
import collections, concurrent.futures as cf, json, pathlib, subprocess
S = pathlib.Path(__file__).resolve().parents[1] / "s09"; REPO = dict(core="home-assistant/core", pandas="pandas-dev/pandas", sqlglot="tobymao/sqlglot", uv="astral-sh/uv")
bad = json.loads((S / "sample.json").read_text())["bad"]
def one(k):
    r, n = k.split("/"); g = lambda p: json.loads(subprocess.run(["gh", "api", f"repos/{REPO[r]}/pulls/{n}{p}"], capture_output=True, text=True, check=True).stdout)
    p = g(""); rv = [x for x in g("/reviews?per_page=100") if x["user"] and x["user"]["type"] == "User" and x["user"]["login"] != p["user"]["login"] and x["submitted_at"] and x["submitted_at"] <= p["merged_at"]]
    return k, any(x["state"] == "APPROVED" for x in rv), bool(rv)
with cf.ThreadPoolExecutor(6) as ex: res = list(ex.map(one, bad))
c = collections.Counter((k.split("/")[0], a, b) for k, a, b in res); out = dict(n=len(res), approved=sum(a for _, a, _ in res), any_review=sum(b for *_, b in res), by_repo={r: [sum(a for k, a, _ in res if k.startswith(r)), sum(k.startswith(r) for k, *_ in res)] for r in REPO})
(S / "bad_reviews.json").write_text(json.dumps(out)); print(out)
