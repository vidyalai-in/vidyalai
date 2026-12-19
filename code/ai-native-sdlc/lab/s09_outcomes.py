"""Join outcomes to the frozen population. Writes s09/pop.json (numbers, outcome) and s09_raw/blame_texts.json (text to label). Titles and text stay in scratch."""
import json, pathlib, re, subprocess, collections
R = pathlib.Path(__file__).resolve().parents[1]; D = R / "prdata"; S = R / "s09"
import sys; sys.path.insert(0, str(R / "lab")); from s02_stages import load, T
REPO = dict(core="home-assistant/core", pandas="pandas-dev/pandas", sqlglot="tobymao/sqlglot", uv="astral-sh/uv")
pop, blame = {}, []
for r in REPO:
    P, E, H, M = load(r); by = {p["number"]: p for p in P["prs"]}
    for p in P["prs"]:
        if not p["mergedAt"] or p["baseRefName"] != M["branch"] or p["revert_title"] or T(p["mergedAt"]) - T(p["createdAt"]) > 19 * 24: continue
        h = H[p["number"]]; n = p["number"]
        rev = h["reverted_h"] is not None and h["reverted_h"] <= 720; bl = h["blamed_h"] is not None and h["blamed_h"] <= 720
        pop[f"{r}/{n}"] = dict(repo=r, n=n, oid=p["merge_oid"], lines=p["additions"] + p["deletions"], files=p["changedFiles"], kind=p["author_kind"], reverted=rev, named=bl,
                               reverted_h=h["reverted_h"], blamed_h=h["blamed_h"])
        if bl:
            for q in P["prs"]:
                if q["mergedAt"] and not q["revert_title"] and n in q["blames"] and q["number"] > n and 0 <= T(q["mergedAt"]) - T(p["mergedAt"]) <= 720: blame.append((r, n, q["number"]))
(S / "pop.json").write_text(json.dumps(pop))
c = collections.Counter((v["repo"], v["reverted"], v["named"]) for v in pop.values()); print(len(pop)); [print(k, v) for k, v in sorted(c.items())]
out = []
for r, n, q in blame:
    d = json.loads(subprocess.run(["gh", "api", f"repos/{REPO[r]}/pulls/{q}"], capture_output=True, text=True, check=True).stdout)
    t = d["title"] + "\n" + (d["body"] or ""); snip = [t[max(0, m.start() - 260):m.end() + 160] for m in re.finditer(rf"(?:#|/pull/){n}\b", t)]
    out.append(dict(repo=r, n=n, by=q, title=d["title"], snips=snip))
(S.parent / "s09_raw/blame_texts.json").write_text(json.dumps(out, indent=1)); print(len(out))
