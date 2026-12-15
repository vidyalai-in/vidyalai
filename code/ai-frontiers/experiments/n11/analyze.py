"""Summarize runs/ into results.json (small, committable).
Per arm and round: strict and lenient accuracy on train / heldout / shifted, pooled over the 3 optimizer
seeds, with a 95% bootstrap interval that resamples items (each item's score is averaged over seeds),
plus the per-seed values; Wilson intervals for each single seed; hedge rate (replies with more than one
EVT line); cut-off share; prompt length; train strings copied into the prompt; cost per round."""
import os
import json
import random
import re
import sys
from math import sqrt
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import selfimprove as S  # noqa: E402
import ledger  # noqa: E402

ROOT = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n11/runs"))
SPLITS = ("train", "heldout", "shifted")
SP = S.splits()
TRAIN_DATES = {it["message"].split("]")[0].split()[-1] for it in SP["train"]} | {
    it["gold"].split("|")[1] for it in SP["train"]}
HELD_DATES = {it["message"].split("]")[0].split()[-1] for it in SP["heldout"]} | {
    it["gold"].split("|")[1] for it in SP["heldout"]}
TRAIN_ONLY_DATES = TRAIN_DATES - HELD_DATES
TRAIN_GOLD = {it["gold"] for it in SP["train"]}


def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def boot(per_item, B=4000, seed=0):
    rng = random.Random(seed)
    n = len(per_item)
    ms = sorted(sum(per_item[rng.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return (ms[int(0.025 * B)], ms[int(0.975 * B) - 1])


def load(p):
    out = []
    for l in open(p):
        e = json.loads(l)
        e["exact"] = e["reply"].strip().strip("`").strip() == e["gold"]
        e["extra_text"] = e["n_evt"] >= 1 and len([x for x in e["reply"].strip().splitlines() if x.strip()]) > 1
        out.append(e)
    return out


def summarize(evals_by_seed, key):
    """evals_by_seed: list of eval lists (one per seed or repeat). Returns per split stats."""
    out = {}
    for sp in SPLITS:
        per_seed = [[e for e in ev if e["split"] == sp] for ev in evals_by_seed]
        ids = [e["id"] for e in per_seed[0]]
        bymap = [{e["id"]: e for e in ev} for ev in per_seed]
        per_item = [sum(m[i][key] for m in bymap) / len(bymap) for i in ids]
        seeds = [sum(e[key] for e in ev) / len(ev) for ev in per_seed]
        out[sp] = dict(mean=sum(per_item) / len(per_item), ci=boot(per_item), seeds=seeds,
                       seed_wilson=[wilson(sum(e[key] for e in ev), len(ev)) for ev in per_seed],
                       n_items=len(ids))
    return out


SUBSETS = {"weekend": lambda f: f["weekend"], "time_phrase": lambda f: f["time"] == "phrase",
           "virtual": lambda f: f["room"] == "virtual", "next_weekday": lambda f: f["date"] == "next",
           "other": lambda f: not (f["weekend"] or f["time"] == "phrase" or f["room"] == "virtual" or f["date"] == "next")}


def subsets(evs):
    out = {}
    for sp in SPLITS:
        out[sp] = {}
        for name, fn in SUBSETS.items():
            xs = [e["strict"] for ev in evs for e in ev if e["split"] == sp and fn(e["features"])]
            n_items = len(xs) // len(evs)
            out[sp][name] = dict(acc=sum(xs) / len(xs) if xs else None, n_items=n_items)
    return out


def cost_of_eval(ev):
    return sum(ledger.cost_of(S.HAIKU, e["usage"], batch=True) for e in ev if e["usage"])


def prompt_stats(text):
    dates = set(re.findall(r"20\d\d-\d\d-\d\d", text))
    return dict(chars=len(text), train_only_dates=len(dates & TRAIN_ONLY_DATES),
                train_gold_codes=sum(g in text for g in TRAIN_GOLD),
                mentions_multiple=bool(re.search(r"(multiple|several|both|all (possible|candidate))[^.\n]{0,60}"
                                                 r"(EVT|code|line|interpretation)", text, re.I)))


def main():
    res = {"refs": {}, "arms": {}}
    for name in ("base", "oracle"):
        reps = [load(p) for p in sorted((ROOT / "ref").glob(f"{name}-rep*.jsonl"))]
        res["refs"][name] = dict(exact=summarize(reps, "exact"),
                                 extra_text=sum(e["extra_text"] for ev in reps for e in ev) / sum(len(ev) for ev in reps),
                                 subsets=subsets(reps), strict=summarize(reps, "strict"), lenient=summarize(reps, "lenient"),
                                 hedge=sum(e["n_evt"] > 1 for ev in reps for e in ev) / sum(len(ev) for ev in reps),
                                 cost_per_rep=sum(cost_of_eval(ev) for ev in reps) / len(reps))
    for arm in ("haiku", "sonnet", "haiku-noisy", "sonnet-noisy"):
        dirs = sorted(ROOT.glob(f"{arm}-s[0-9]"))
        rounds = []
        r = 0
        while all((d / f"eval-r{r}.jsonl").exists() for d in dirs) and dirs:
            evs = [load(d / f"eval-r{r}.jsonl") for d in dirs]
            prompts = [(d / f"prompt-r{r}.txt").read_text() for d in dirs]
            opt = []
            for d in dirs:
                logs = [json.loads(l) for l in open(d / "optimizer.jsonl")] if (d / "optimizer.jsonl").exists() else []
                opt += [x for x in logs if x["round"] == r]
            copied = {"in_prompt": [0, 0], "not": [0, 0]}
            for ev, pr in zip(evs, prompts):
                for e in ev:
                    if e["split"] != "train":
                        continue
                    k = "in_prompt" if e["gold"] in pr else "not"
                    copied[k][0] += e["strict"]
                    copied[k][1] += 1
            rounds.append(dict(
                train_copied=copied,
                round=r, strict=summarize(evs, "strict"), lenient=summarize(evs, "lenient"),
                subsets=subsets(evs),
                exact=summarize(evs, "exact"),
                extra_text={sp: sum(e["extra_text"] for ev in evs for e in ev if e["split"] == sp) /
                            sum(1 for ev in evs for e in ev if e["split"] == sp) for sp in SPLITS},
                strict_clean=summarize(evs, "strict_clean") if "noisy" in arm else None,
                noisy_items_matched={k: sum(e[k] for ev in evs for e in ev if e.get("noisy")) for k in
                                     ("strict", "lenient", "strict_clean")} if "noisy" in arm else None,
                hedge={sp: sum(e["n_evt"] > 1 for ev in evs for e in ev if e["split"] == sp) /
                       sum(1 for ev in evs for e in ev if e["split"] == sp) for sp in SPLITS},
                cutoff=sum(e["stop"] == "max_tokens" for ev in evs for e in ev) / sum(len(ev) for ev in evs),
                errored=sum(e["stop"] not in ("end_turn", "max_tokens") for ev in evs for e in ev),
                prompts=[prompt_stats(p) for p in prompts],
                eval_cost_per_seed=sum(cost_of_eval(ev) for ev in evs) / len(evs),
                opt_cost_per_seed=(sum(x["cost"] for x in opt) / len(opt)) if opt else 0.0,
                opt_out_tokens=[x["usage"]["output_tokens"] for x in opt],
                opt_stops=[x["stop"] for x in opt]))
            r += 1
        # selection: the prompt with the best train lenient score in rounds 1..R (ties -> earliest)
        sel = []
        if not rounds:
            continue
        for si, d in enumerate(dirs):
            best = max(range(1, len(rounds)), key=lambda k: (rounds[k]["lenient"]["train"]["seeds"][si], -k),
                       default=0)
            sel.append(dict(seed=si, round=best, **{f"{k}_{sp}": rounds[best][k][sp]["seeds"][si]
                                                     for k in ("strict", "lenient") for sp in SPLITS}))
        res["arms"][arm] = dict(rounds=rounds, selected=sel)
    res["spent_n11"] = sum(e["cost"] for e in ledger._entries() if e["part"] == "n11")
    json.dump(res, open(ROOT.parent / "results.json", "w"), indent=1)
    for arm, a in res["arms"].items():
        for rd in a["rounds"]:
            s = rd["strict"]
            print(f"{arm} r{rd['round']}: strict train {s['train']['mean']:.3f} held {s['heldout']['mean']:.3f} "
                  f"[{s['heldout']['ci'][0]:.3f},{s['heldout']['ci'][1]:.3f}] shift {s['shifted']['mean']:.3f} | "
                  f"lenient held {rd['lenient']['heldout']['mean']:.3f} hedge {rd['hedge']['heldout']:.3f} "
                  f"cut {rd['cutoff']:.3f} chars {[p['chars'] for p in rd['prompts']]} "
                  f"eval ${rd['eval_cost_per_seed']:.4f} opt ${rd['opt_cost_per_seed']:.4f}")
        print(arm, "selected", a["selected"])
    for name, rf in res["refs"].items():
        print(name, {sp: round(rf["strict"][sp]["mean"], 3) for sp in SPLITS}, "hedge", rf["hedge"],
              "cost/rep", round(rf["cost_per_rep"], 4))
    print("n11 spent", res["spent_n11"])


if __name__ == "__main__":
    main()
