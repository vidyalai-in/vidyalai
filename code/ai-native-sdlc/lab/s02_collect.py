"""Collect pull-request timestamps for one GitHub repo (read-only, via `gh api graphql`).

Usage: python3 s02_collect.py OWNER/REPO --since 2026-07-01 --until 2026-10-31 --sample 600 --out prdata
Writes <out>/<repo>.prs.json (every PR in the window) and <repo>.detail.json (a random sample with reviews and CI).
Logins are hashed with a secret salt before anything is saved; titles and bodies are only used to set flags.
"""
import argparse, datetime as dt, hashlib, hmac, json, pathlib, random, re, secrets, subprocess, sys, time

AGENTS = {"copilot-swe-agent", "copilot", "devin-ai-integration", "google-labs-jules", "cursor", "claude", "openai-codex", "chatgpt-codex-connector"}
COST = {"points": 0, "calls": 0}

def gql(query, **v):
    args = ["gh", "api", "graphql", "-f", "query=" + query]
    for k, x in v.items():
        args += ["-F" if isinstance(x, int) else "-f", f"{k}={x}"] if x is not None else []
    for attempt in range(6):
        p = subprocess.run(args, capture_output=True, text=True, timeout=120)
        try: d = json.loads(p.stdout)
        except ValueError: d = {}
        if d.get("data") and d["data"].get("rateLimit"):
            COST["points"] += d["data"]["rateLimit"]["cost"]; COST["calls"] += 1
            if d["data"]["rateLimit"]["remaining"] < 600: sys.exit("stopping: GraphQL budget nearly used")
            return d["data"]
        print("retry", attempt, (p.stderr or p.stdout)[:150], file=sys.stderr)
        time.sleep(5 * 2 ** attempt)
    raise RuntimeError("query failed six times")

PR = """number createdAt mergedAt closedAt isDraft additions deletions changedFiles baseRefName title body
  author{__typename login} mergedBy{__typename login} mergeCommit{oid}"""
SEARCH = "query($q:String!,$n:Int!,$c:String){rateLimit{cost remaining} search(query:$q,type:ISSUE,first:$n,after:$c){issueCount pageInfo{hasNextPage endCursor} nodes{... on PullRequest{%s}}}}" % PR
DETAIL = """number commits(first:1){totalCount nodes{commit{authoredDate committedDate}}}
  last:commits(last:1){nodes{commit{authoredDate committedDate checkSuites(first:15){nodes{checkRuns(first:40){nodes{startedAt completedAt conclusion}}}}}}}
  timelineItems(first:30,itemTypes:[READY_FOR_REVIEW_EVENT,CONVERT_TO_DRAFT_EVENT,REVIEW_REQUESTED_EVENT]){nodes{__typename
    ... on ReadyForReviewEvent{createdAt} ... on ConvertToDraftEvent{createdAt} ... on ReviewRequestedEvent{createdAt}}}
  reviews(first:60){totalCount nodes{submittedAt state author{__typename login}}}"""

def detail(repo, nums, prs, who):
    """Reviews, commits, draft events and CI times for the given PR numbers, ten per query."""
    owner, name = repo.split("/")
    det = []
    for i in range(0, len(nums), 10):
        body = " ".join(f"p{n}:pullRequest(number:{n}){{{DETAIL}}}" for n in nums[i:i + 10])
        r = gql("query($o:String!,$r:String!){rateLimit{cost remaining} repository(owner:$o,name:$r){%s}}" % body, o=owner, r=name)["repository"]
        for p in r.values():
            f, l = p["commits"]["nodes"], p["last"]["nodes"]
            runs = [c for su in (l[0]["commit"]["checkSuites"]["nodes"] if l else []) for c in su["checkRuns"]["nodes"] if c["startedAt"] and c["completedAt"] and c["conclusion"] not in ("SKIPPED", "NEUTRAL")]
            stop = prs[p["number"]]["mergedAt"] or prs[p["number"]]["closedAt"] or "9999"   # ignore jobs that ended after the merge
            cs = [c for c in runs if c["completedAt"] <= stop]
            det.append(dict(number=p["number"], commits=p["commits"]["totalCount"], first_authored=f[0]["commit"]["authoredDate"] if f else None, last_committed=l[0]["commit"]["committedDate"] if l else None,
                ci_start=min((c["startedAt"] for c in cs), default=None), ci_end=max((c["completedAt"] for c in cs), default=None), ci_runs=len(cs), ci_runs_after=len(runs) - len(cs),
                events=[[e["__typename"], e["createdAt"]] for e in p["timelineItems"]["nodes"]], n_reviews=p["reviews"]["totalCount"],
                reviews=[[x["submittedAt"], x["state"], *who(x["author"])] for x in p["reviews"]["nodes"]]))
    return det

def main():
    a = argparse.ArgumentParser(); a.add_argument("repo"); a.add_argument("--since", required=True); a.add_argument("--until", required=True)
    a.add_argument("--sample", type=int, default=600); a.add_argument("--seed", type=int, default=20261219); a.add_argument("--out", default="prdata")
    a = a.parse_args(); owner, name = a.repo.split("/"); out = pathlib.Path(a.out); out.mkdir(exist_ok=True)
    saltf = out / ".salt"                       # delete this file when every repo is collected
    if not saltf.exists(): saltf.write_text(secrets.token_hex(32)); saltf.chmod(0o600)
    salt = saltf.read_text().encode()
    def who(u):
        """(pseudonym, kind); kind is human, bot, agent or ghost (deleted account)."""
        if not u: return None, "ghost"
        l = u["login"].lower().removesuffix("[bot]")
        kind = "agent" if l in AGENTS and u["__typename"] == "Bot" or l == "copilot" else "bot" if u["__typename"] == "Bot" or u["login"].endswith("[bot]") or re.search(r"(^|[-_])bot$", l) else "human"
        return hmac.new(salt, (a.repo + l).encode(), hashlib.sha256).hexdigest()[:10], kind
    day, d0, d1 = dt.timedelta(days=1), dt.date.fromisoformat(a.since), dt.date.fromisoformat(a.until)
    prs, expected, start, step = {}, 0, d0, 8
    while start <= d1:                          # search returns at most 1,000 results, so walk the window in slices
        end = min(start + day * (step - 1), d1); cur = None; first = True
        while True:
            q = f"repo:{a.repo} is:pr created:{start}..{end} sort:created-asc"
            s = gql(SEARCH, q=q, n=50, c=cur)["search"]
            if first and s["issueCount"] > 950 and step > 1: step = max(1, step // 2); break
            if first: expected += s["issueCount"]; first = False
            for p in s["nodes"]:
                t, b = p.pop("title") or "", p.pop("body") or ""
                who_a, kind = who(p.pop("author")); mb = p.pop("mergedBy"); who_m, kind_m = who(mb)
                refs = re.findall(r"^\s*(?:This )?reverts? (?:PR |pull request )?(?:" + re.escape(a.repo) + r")?#(\d+)", b, re.I | re.M)
                refs += re.findall(r"^\s*(?:This )?reverts? https://github.com/" + re.escape(a.repo) + r"/pull/(\d+)", b, re.I | re.M)
                cause = r"(?:regress(?:ed|ion)?|introduced|caused|broken|broke|bug)\b[^.\n]{0,60}?(?:#|/pull/)(\d+)"
                p.update(author=who_a, author_kind=kind, merged_by=who_m, merged_by_kind=kind_m if mb else None, merge_oid=(p.pop("mergeCommit") or {}).get("oid"),
                    revert_title=bool(re.match(r"\W*(\[[^\]]*\]\s*)?revert\b", t, re.I)), reverts=sorted({int(x) for x in refs}), title_pr_refs=[int(x) for x in re.findall(r"#(\d+)", t)] if re.match(r"\W*revert\b", t, re.I) else [],
                    reland_title=bool(re.search(r"\bre-?(land|apply)\b", t, re.I)), fix_title=bool(re.search(r"\b(fix|fixes|fixed|fixing|hotfix|regression)\b", t, re.I)), blames=sorted({int(x) for x in re.findall(cause, t + "\n" + b, re.I)}))
                prs[p["number"]] = p
            if not s["pageInfo"]["hasNextPage"]: start = end + day; break
            cur = s["pageInfo"]["endCursor"]
    rows = [prs[n] for n in sorted(prs)]
    meta = dict(repo=a.repo, since=a.since, until=a.until, expected=expected, collected=len(rows), read_at=dt.datetime.now(dt.UTC).isoformat()[:19] + "Z")
    (out / f"{name}.prs.json").write_text(json.dumps({"meta": meta, "prs": rows}))
    nums = [r["number"] for r in rows]
    if len(nums) > a.sample: nums = sorted(random.Random(a.seed).sample(nums, a.sample))
    det = detail(a.repo, nums, prs, who)
    meta2 = {**meta, "sample": len(det), "seed": a.seed, "cost": COST}
    (out / f"{name}.detail.json").write_text(json.dumps({"meta": meta2, "prs": det}))
    print(json.dumps(meta2))

if __name__ == "__main__": main()
