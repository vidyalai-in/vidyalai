"""Where do merged pull requests wait? Usage: python3 stage_waits.py OWNER/REPO"""
import json, statistics, subprocess, sys
from datetime import datetime

QUERY = """query($owner:String!,$name:String!){repository(owner:$owner,name:$name){
  pullRequests(states:MERGED,first:100,orderBy:{field:CREATED_AT,direction:DESC}){nodes{
    createdAt mergedAt author{__typename login}
    reviews(first:50){nodes{submittedAt state author{__typename login}}}}}}}"""
owner, name = sys.argv[1].split("/")
out = subprocess.run(["gh", "api", "graphql", "-f", "query=" + QUERY, "-f", "owner=" + owner, "-f", "name=" + name],
                     capture_output=True, text=True, check=True).stdout
person = lambda x: x["author"] and x["author"]["__typename"] == "User"
hours = lambda a, b: (datetime.fromisoformat(b) - datetime.fromisoformat(a)).total_seconds() / 3600
waits = {"opened to first review": [], "first review to last approval": [], "last approval to merge": []}
prs = [p for p in json.loads(out)["data"]["repository"]["pullRequests"]["nodes"] if person(p)]
for p in prs:
    seen = [r for r in p["reviews"]["nodes"] if person(r) and r["submittedAt"]
            and r["submittedAt"] <= p["mergedAt"] and r["author"]["login"] != p["author"]["login"]]
    approved = [r["submittedAt"] for r in seen if r["state"] == "APPROVED"]
    if approved:
        first, last = min(r["submittedAt"] for r in seen), max(approved)
        for w, a, b in zip(waits.values(), (p["createdAt"], first, last), (first, last, p["mergedAt"])):
            w.append(hours(a, b))
print(f"{len(prs)} merged PRs by people, {len(waits['last approval to merge'])} approved by another person")
for label, w in waits.items():
    if len(w) > 1:
        print(f"{label:30} median {statistics.median(w):6.1f} h   p90 {statistics.quantiles(w, n=10)[8]:6.1f} h")
