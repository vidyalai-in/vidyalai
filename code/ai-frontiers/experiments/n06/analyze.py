"""Summarize AI Frontiers Part 6 runs into results.json (small) and print tables.

usage: analyze.py [ARM_PREFIX ...]   (default: every arm found)
"""
import os
import json, math, random, re, sys
from collections import Counter, defaultdict
from pathlib import Path

RUNS = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n06/runs"))
OUT = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n06/results.json"))


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def boot_ci(by_task, stat=lambda xs: sum(xs) / len(xs), n=4000, seed=0):
    """Cluster bootstrap over tasks: by_task maps task -> list of per-run values."""
    rng = random.Random(seed)
    tasks = sorted(by_task)
    means = []
    for _ in range(n):
        vals = []
        for t in (rng.choice(tasks) for _ in tasks):
            vals += by_task[t]
        means.append(stat(vals))
    means.sort()
    return (means[int(0.025 * n)], means[int(0.975 * n) - 1])


GIT_SYNC = re.compile(r"\bgit\s+(pull|push|fetch|merge|rebase|commit|add|stash|reset|checkout|cherry-pick|restore|rm)\b")
READ = re.compile(r"\b(cat|sed -n|head|tail|ls|grep|find|git (log|show|status|diff|branch))\b")
SLEEP = re.compile(r"\bsleep\s+\d")


def classify(ev, pkg):
    """One label per agent turn, first match wins."""
    if ev.get("note", "").startswith("cut off"):
        return "cut off"
    if ev.get("note") == "ended session":
        return "ended"
    tool, inp = ev.get("tool"), ev.get("input", {}) or {}
    authored = [m for m in ev.get("authored", []) if m != "__init__"]
    if authored:
        return "wrote module code"
    cmd = inp.get("command", "") if tool == "bash" else ""
    path = inp.get("path", "")
    if tool in ("write_file", "str_replace"):
        if path.endswith("NOTES.md"):
            return "coordination notes"
        if path.endswith("__init__.py"):
            return "edited __init__.py"
        return "other edit"
    if "__init__" in " ".join(ev.get("authored", [])):
        return "edited __init__.py"
    if SLEEP.search(cmd):
        return "waited (sleep)"
    if re.search(r">>?\s*NOTES\.md|tee (-a )?NOTES\.md|open\(['\"]NOTES\.md['\"], *['\"][aw]", cmd):
        if not GIT_SYNC.search(cmd):
            return "coordination notes"
        return "notes + git sync"
    if GIT_SYNC.search(cmd):
        return "git sync / merge"
    if "run_examples" in cmd or "python3" in cmd:
        return "ran checks"
    if READ.search(cmd):
        return "read / inspect"
    return "other"


RESOLVE = [("abort or reset", re.compile(r"(merge|rebase) --abort|reset (-q )?--hard|rebase --skip")),
           ("took one side", re.compile(r"checkout (-q )?--(ours|theirs)|-X ?(ours|theirs)|--strategy-option")),
           ("rewrote the file", re.compile(r"cat > |write_file|printf .*>|python3 -")),]


def analyze_run(d):
    s = json.loads((d / "summary.json").read_text())
    evs = [json.loads(l) for l in (d / "events.jsonl").read_text().splitlines() if l.strip()]
    pkg = s["pkg"]
    labels = Counter(classify(e, pkg) for e in evs)
    # merge conflicts: each tool output reporting CONFLICT lines, per agent, with the files named
    conflicts, conflict_files, resolutions = 0, Counter(), Counter()
    by_agent = defaultdict(list)
    for e in evs:
        by_agent[e["agent"]].append(e)
    for a, es in by_agent.items():
        for i, e in enumerate(es):
            out = e.get("output") or ""
            files = re.findall(r"CONFLICT \([^)]*\): (?:Merge conflict in )?(\S+)", out)
            if not files:
                continue
            conflicts += 1
            for f in files:
                conflict_files[f.split("/")[-1]] += 1
            nxt = " ".join(json.dumps(x.get("input", {})) + " " + (x.get("tool") or "") for x in es[i:i + 4])
            how = next((name for name, rx in RESOLVE if rx.search(nxt)), "resolved by hand or left")
            resolutions[how] += 1
    # duplicated work: module files with versions first produced by two or more agents
    authors = defaultdict(set)
    for k in s.get("authors", {}):
        f, a = k.split("|")
        authors[f].add(a)
    mods = [m for m in s["per_module"]]
    per_agent = Counter(a for m in mods for a in authors.get(m, ()))
    whole = sum(1 for a, k in per_agent.items() if k >= len(mods) - 1)
    dup = sum(1 for m in mods if len(authors.get(m, ())) >= 2)
    written = sum(1 for m in mods if authors.get(m))
    # lost work: a module that some clone had passing more hidden cases than main
    lost = 0
    for m in mods:
        best = max((c["per_module"].get(m, [0, 0])[0] for c in s["clones"].values()), default=0)
        if best > s["per_module"][m][0]:
            lost += 1
    hist = s.get("main_history", [])
    t_final = None
    for h in hist:
        if h["passed"] == s["passed"]:
            t_final = h["t"]
            break
    u = s["usage"]
    return {
        "run": s["run_id"], "arm": s["run_id"].split("-")[0], "task": pkg, "n": s["n_agents"],
        "budget_total": s["budget_total"], "passed": s["passed"], "total": s["total"],
        "rate": s["passed"] / s["total"], "all_pass": s["passed"] == s["total"],
        "wall_s": s["wall_s"], "t_final": t_final if s["passed"] > 0 else None,
        "cost": s["cost"], "calls": s["calls"],
        "tokens": u.get("input", 0) + u.get("cache_read", 0) + u.get("cache_write", 0) + u.get("output", 0),
        "out_tokens": u.get("output", 0), "cutoffs": s["cutoffs"], "pushes": len(hist),
        "conflicts": conflicts, "conflict_files": dict(conflict_files), "resolutions": dict(resolutions),
        "markers_on_main": len(s["conflict_marker_files"]), "dup_modules": dup, "modules_written": written,
        "lost_modules": lost, "agents_wrote_most": whole, "labels": dict(labels), "turns": len(evs), "import_error": bool(s["import_error"]),
        "errors": s["errors"], "out_cap": s.get("out_cap"),
    }


def main(prefixes):
    rows = [analyze_run(d) for d in sorted(RUNS.iterdir()) if (d / "summary.json").exists()]
    if prefixes:
        rows = [r for r in rows if r["arm"] in prefixes]
    arms = sorted({r["arm"] for r in rows}, key=lambda a: [r["arm"] for r in rows].index(a))
    res = {"arms": {}, "runs": rows}
    solo = {r["task"] + r["run"][-3:]: r for r in rows if r["arm"] == "solo"}
    usolo = {r["task"] + r["run"][-3:]: r for r in rows if r["arm"] == "usolo"}
    for a in arms:
        rs = [r for r in rows if r["arm"] == a]
        bt = defaultdict(list)
        for r in rs:
            bt[r["task"]].append(r)
        def ci(key, f=lambda r, k: r[k]):
            return boot_ci({t: [f(r, key) for r in v] for t, v in bt.items()})
        k = sum(r["all_pass"] for r in rs)
        lab = Counter()
        for r in rs:
            lab.update(r["labels"])
        tf = [r["t_final"] for r in rs if r["t_final"] is not None]
        entry = {
            "runs": len(rs), "tasks": len(bt), "n_agents": rs[0]["n"], "budget_total": rs[0]["budget_total"],
            "rate": sum(r["rate"] for r in rs) / len(rs), "rate_ci": ci("rate"),
            "all_pass": k, "all_pass_ci": wilson(k, len(rs)),
            "wall_mean": sum(r["wall_s"] for r in rs) / len(rs), "wall_ci": ci("wall_s"),
            "t_final_median": sorted(tf)[len(tf) // 2] if tf else None, "t_final_n": len(tf),
            "cost_mean": sum(r["cost"] for r in rs) / len(rs), "cost_ci": ci("cost"),
            "tokens_mean": sum(r["tokens"] for r in rs) / len(rs),
            "calls_mean": sum(r["calls"] for r in rs) / len(rs),
            "cutoff_share": sum(r["cutoffs"] for r in rs) / max(1, sum(r["calls"] for r in rs)),
            "conflicts_mean": sum(r["conflicts"] for r in rs) / len(rs),
            "runs_with_conflict": sum(r["conflicts"] > 0 for r in rs),
            "dup_mean": sum(r["dup_modules"] for r in rs) / len(rs),
            "lost_mean": sum(r["lost_modules"] for r in rs) / len(rs),
            "markers_runs": sum(r["markers_on_main"] > 0 for r in rs),
            "labels_per_run": {l: v / len(rs) for l, v in lab.most_common()},
            "resolutions": dict(sum((Counter(r["resolutions"]) for r in rs), Counter())),
            "conflict_files": dict(sum((Counter(r["conflict_files"]) for r in rs), Counter())),
        }
        entry["whole_mean"] = sum(r["agents_wrote_most"] for r in rs) / len(rs)
        tfb = {t: [r["t_final"] for r in v if r["t_final"] is not None] for t, v in bt.items()}
        tfb = {t: v for t, v in tfb.items() if v}
        if tfb:
            entry["t_final_mean"] = sum(sum(v) for v in tfb.values()) / sum(len(v) for v in tfb.values())
            entry["t_final_ci"] = boot_ci(tfb)
        pt = defaultdict(list)
        pw, pc = defaultdict(list), defaultdict(list)
        for r in rs:
            key = r["task"] + r["run"][-3:]
            base = solo.get(key) if not a.startswith("u") else usolo.get(key)
            if base and r is not base and r["t_final"] is not None and base["t_final"] is not None:
                pt[r["task"]].append(r["t_final"] - base["t_final"])
            if base and r is not base:
                pw[r["task"]].append(r["wall_s"] - base["wall_s"])
                pc[r["task"]].append(r["cost"] / base["cost"])
        if pt:
            v = [x for l in pt.values() for x in l]
            entry["t_final_diff"] = sum(v) / len(v); entry["t_final_diff_ci"] = boot_ci(pt); entry["t_final_pairs"] = len(v)
        if pc:
            v = [x for l in pc.values() for x in l]
            entry["cost_ratio"] = sum(v) / len(v); entry["cost_ratio_ci"] = boot_ci(pc)
        # paired difference in pass rate against solo, same task and repeat
        pairs = defaultdict(list)
        for r in rs:
            key = r["task"] + r["run"][-3:]
            if key in solo and a != "solo":
                pairs[r["task"]].append(r["rate"] - solo[key]["rate"])
        if pairs:
            vals = [x for v in pairs.values() for x in v]
            entry["diff_vs_solo"] = sum(vals) / len(vals)
            entry["diff_vs_solo_ci"] = boot_ci(pairs)
            entry["pairs"] = len(vals)
        res["arms"][a] = entry
    OUT.write_text(json.dumps(res, indent=1))
    hdr = f"{'arm':10s} {'runs':>4s} {'rate':>6s} {'95% CI':>13s} {'all':>6s} {'dVsSolo':>8s} {'wall':>6s} {'tFin':>6s} {'$/run':>7s} {'tok/run':>8s} {'confl':>5s} {'dup':>4s} {'lost':>4s} {'cut%':>5s}"
    print(hdr)
    for a, e in res["arms"].items():
        d = f"{e.get('diff_vs_solo', 0):+.3f}" if "diff_vs_solo" in e else "   -"
        print(f"{a:10s} {e['runs']:4d} {e['rate']:6.3f} ({e['rate_ci'][0]:.2f}-{e['rate_ci'][1]:.2f}) {e['all_pass']:3d}/{e['runs']:<2d} {d:>8s} "
              f"{e['wall_mean']:6.1f} {str(e['t_final_median']):>6s} {e['cost_mean']:7.4f} {e['tokens_mean']/1e3:7.0f}k {e['conflicts_mean']:5.2f} {e['dup_mean']:4.2f} {e['lost_mean']:4.2f} {100*e['cutoff_share']:5.1f}")
    for a, e in res["arms"].items():
        print(a, "tfinal", round(e.get("t_final_mean", 0), 1), [round(x, 1) for x in e.get("t_final_ci", [])],
              "dT", round(e.get("t_final_diff", 0), 1), [round(x, 1) for x in e.get("t_final_diff_ci", [])],
              "costx", round(e.get("cost_ratio", 0), 2), [round(x, 2) for x in e.get("cost_ratio_ci", [])], "whole", round(e["whole_mean"], 2))
    for a, e in res["arms"].items():
        print(a, {k: round(v, 2) for k, v in e["labels_per_run"].items()}, e["resolutions"], e["conflict_files"])


if __name__ == "__main__":
    main(sys.argv[1:])
