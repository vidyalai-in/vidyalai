"""Join commit history to the collected PRs: which merged PR was later reverted, when it first shipped in a tag,
and whether a fix-titled PR touched the same files soon after. Reads the bare clones, writes <repo>.hist.json.
Usage: python3 s02_history.py prdata REPO...   (no network; commit subjects are only used to set flags)"""
import bisect, collections, datetime as dt, json, pathlib, re, subprocess, sys
root = pathlib.Path(sys.argv[1])
RELEASE = dict(codex=r"rust-v\d", runtime=r"v11\.", vscode=r"1\.\d+\.\d+$", core=r"2026\.", uv=r"\d", pandas=r"v\d", prometheus=r"v3\.", sqlglot=r"v\d")
def git(d, *a): return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True, errors="replace", check=True).stdout
iso = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
for name in sys.argv[2:]:
    d = root / "git" / f"{name}.git"; data = json.loads((root / f"{name}.prs.json").read_text()); prs = data["prs"]
    by_num = {p["number"]: p for p in prs}; by_oid = {p["merge_oid"]: p for p in prs if p["merge_oid"] and p["mergedAt"]}
    branch = git(d, "symbolic-ref", "--short", "HEAD").strip()
    log = git(d, "log", branch, "--format=%x1e%H%x1f%ct%x1f%s%x1f%b").split("\x1e")[1:]
    commits = [c.split("\x1f") for c in log]; sha_time = {c[0]: int(c[1]) for c in commits}
    sha_pr = {c[0]: (by_oid[c[0]]["number"] if c[0] in by_oid else int(m[-1]) if (m := re.findall(r"\(#(\d+)\)", c[2])) else None) for c in commits}
    rev = collections.defaultdict(list)          # reverted PR number -> [(time, how)]
    subj = orphan = 0
    for sha, t, s, b in commits:
        t = int(t)
        if re.match(r"\W*(\[[^\]]*\]\s*)?revert\b", s, re.I): subj += t >= iso(data["meta"]["since"] + "T00:00:00Z")
        for x in re.findall(r"[Tt]his reverts commit ([0-9a-f]{7,40})", b):
            full = next((k for k in sha_time if k.startswith(x)), None)
            if full and sha_pr.get(full): rev[sha_pr[full]].append((t, "git"))
            elif not full or not sha_pr.get(full): orphan += 1        # reverts a commit that came from no known PR
        if (m := re.match(r'\W*(?:\[[^\]]*\]\s*)?revert:? "(.+?)"?(?: \(#\d+\))?$', s, re.I)):      # Revert "original subject"
            want = re.sub(r"\s*\(#\d+\)$", "", m[1]).strip('" ')
            hit = next((h for h, ht, hs, _ in commits if int(ht) <= t and h != sha and re.sub(r"\s*\(#\d+\)$", "", hs) == want), None)
            if hit and sha_pr.get(hit): rev[sha_pr[hit]].append((t, "git"))
        if re.match(r"\W*(\[[^\]]*\]\s*)?revert\b", s, re.I):
            for x in re.findall(r"^\s*reverts?:? (?:PR )?#(\d+)", s + "\n" + b, re.I | re.M):
                if int(x) in by_num and int(x) != sha_pr.get(sha): rev[int(x)].append((t, "git"))
    later = sorted((p for p in prs if p["mergedAt"]), key=lambda p: p["mergedAt"])
    blamed = collections.defaultdict(list)
    for p in later:
        t = iso(p["mergedAt"])
        for n in set(p["reverts"]) | (set(p["title_pr_refs"]) if p["revert_title"] else set()):
            if n != p["number"] and n in by_num: rev[n].append((t, "pr"))
        if not p["revert_title"]:
            for n in p["blames"]:
                if n < p["number"] and n in by_num: blamed[n].append(t)
    files = {}
    cur = None
    oids = [p["merge_oid"] for p in later if p["merge_oid"] in sha_time]      # ask for each merge commit's own files
    listing = subprocess.run(["git", "-C", str(d), "log", "--no-walk=unsorted", "--stdin", "--no-renames", "-m", "--first-parent", "--format=%x1e%H", "--name-only"],
                             input="\n".join(oids), capture_output=True, text=True, errors="replace", check=True).stdout
    for line in listing.split("\n"):
        if line.startswith("\x1e"): cur = line[1:]; files[cur] = []
        elif line and cur: files[cur].append(line)
    assert sum(map(len, files.values())) > len(files) / 2, "no file lists parsed"
    freq = collections.Counter(f for fs in files.values() for f in fs); n_c = max(1, len(files))
    skip = {f for f, c in freq.items() if c / n_c > 0.02 and c > 10}   # changelogs, lock files: touched by everything
    touch = collections.defaultdict(list)
    for p in later:
        if p["fix_title"] and not p["revert_title"]:
            for f in files.get(p["merge_oid"], []):
                if f not in skip: touch[f].append((iso(p["mergedAt"]), p["number"]))
    # releases: tags in date order, each tag "ships" every merge it contains and no earlier tag did
    tags = [l.split("\x1f") for l in git(d, "for-each-ref", "refs/tags", "--sort=creatordate", "--format=%(refname:short)%1f%(creatordate:unix)").splitlines()]
    since = iso(data["meta"]["since"] + "T00:00:00Z")
    pre = re.compile(r"alpha|beta|preview|nightly|insider|dev|\drc|rc\.?\d|\db\d|-pre", re.I)
    def first_tag(tags):
        shipped, seen = {}, []
        for tag, t in tags:
            if int(t or 0) >= since:
                for sha in git(d, "rev-list", tag, *seen).split(): shipped.setdefault(sha, int(t))
            seen.append("^" + tag)
        return shipped
    tags = [x for x in tags if re.match(RELEASE[name], x[0])]       # only the product's own releases
    stable_tags = [x for x in tags if not pre.search(x[0])]
    shipped, stable = first_tag(tags), first_tag(stable_tags)
    out = {}
    for p in later:
        t = iso(p["mergedAt"]); n = p["number"]; r = sorted(x for x in rev.get(n, []) if x[0] >= t - 60)
        nxt = [tt for f in files.get(p["merge_oid"], []) if f not in skip for tt, m in touch.get(f, []) if tt > t and m != n]
        out[n] = dict(on_default=p["merge_oid"] in sha_time, reverted_h=round((r[0][0] - t) / 3600, 2) if r else None, revert_how=sorted({h for _, h in r}),
            blamed_h=round((min(b) - t) / 3600, 2) if (b := [x for x in blamed.get(n, []) if x >= t]) else None,
            refix_h=round((min(nxt) - t) / 3600, 2) if nxt else None, files_known=p["merge_oid"] in files,
            ship_h=round((shipped[p["merge_oid"]] - t) / 3600, 2) if p["merge_oid"] in shipped else None,
            stable_h=round((stable[p["merge_oid"]] - t) / 3600, 2) if p["merge_oid"] in stable else None)
    info = dict(repo=data["meta"]["repo"], branch=branch, commits=len(commits), revert_subjects=subj, orphan_reverts=orphan, tags_since=sum(int(t or 0) >= since for _, t in tags), skipped_files=len(skip), stable_tags_since=sum(int(t or 0) >= since for _, t in stable_tags), last_stable=[x[0] for x in stable_tags[-3:]],
        revert_prs_in_window=sum(p["revert_title"] for p in later), unresolved=sum(p["revert_title"] and not (p["reverts"] or p["title_pr_refs"]) for p in later))
    (root / f"{name}.hist.json").write_text(json.dumps({"meta": info, "prs": out}))
    print(json.dumps(info), "reverted:", sum(v["reverted_h"] is not None for v in out.values()), "of", len(out))
