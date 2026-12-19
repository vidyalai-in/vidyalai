"""Compute the two numbers defined in metrics.yaml. Usage: python3 delivery_metrics.py metrics.yaml"""
import json, re, statistics, subprocess, sys
from datetime import datetime, timedelta
import yaml

cfg = yaml.safe_load(open(sys.argv[1])); repo, pop = cfg["repo"], cfg["population"]
start, end = cfg["period"]["start"], cfg["period"]["end"]
window = timedelta(days=cfg["quality"]["revert_window_days"])
QUERY = """query($q:String!,$after:String){search(query:$q,type:ISSUE,first:100,after:$after){
  pageInfo{hasNextPage endCursor} nodes{... on PullRequest{number body createdAt mergedAt author{__typename}}}}}"""
when = datetime.fromisoformat
everything, day = [], start
while day <= end + window:                     # one day at a time: GitHub search stops at 1,000 results
    after = []
    while after is not None:
        q = f"q=repo:{repo} is:pr is:merged base:{pop['base_branch']} merged:{day}"
        out = subprocess.run(["gh", "api", "graphql", "-f", "query=" + QUERY, "-f", q, *after], capture_output=True, text=True, check=True).stdout
        page = json.loads(out)["data"]["search"]; everything += page["nodes"]
        after = ["-f", "after=" + page["pageInfo"]["endCursor"]] if page["pageInfo"]["hasNextPage"] else None
    day += timedelta(days=1)
is_bot = lambda p: bool(p["author"]) and p["author"]["__typename"] == "Bot"
mine = {p["number"]: p for p in everything if when(p["mergedAt"]).date() <= end and not (pop["exclude_bot_authors"] and is_bot(p))}
pattern = rf"^\s*reverts (?:(?:{re.escape(repo)})?#|https://github\.com/{re.escape(repo)}/pull/)(\d+)"
reverted = {int(n) for p in everything for n in re.findall(pattern, p["body"] or "", re.I | re.M)
            if int(n) in mine and timedelta(0) <= when(p["mergedAt"]) - when(mine[int(n)]["mergedAt"]) <= window}
hours = [(when(p["mergedAt"]) - when(p["createdAt"])).total_seconds() / 3600 for p in mine.values()]
print(f"{repo}, merged {start} to {end}: {len(mine)} PRs")
print(f"speed:   median {statistics.median(hours):.1f} h from opened to merged (p90 {statistics.quantiles(hours, n=10)[8]:.1f} h)")
print(f"quality: {len(reverted)} reverted within {window.days} days = {1000 * len(reverted) / len(mine):.1f} per 1,000 merged")
