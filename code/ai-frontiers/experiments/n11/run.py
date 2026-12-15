"""Part 11 main run. Arms: optimizer = Haiku 5.5 (seeds 0-2) or Sonnet 5.5 (seeds 0-2), R rounds each.
Round r: evaluate every run's current prompt on train (40) + heldout (100) + shifted (100) in one
Message Batch, then each run's optimizer writes the round r+1 prompt from its train failures.
References: BASE_PROMPT and ORACLE_PROMPT, 3 repeats each on all 240 items, in the round-0 batch.
State lives under runs/; rerunning resumes. Usage: python run.py <until_round>"""
import os
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import selfimprove as S  # noqa: E402
import ledger  # noqa: E402

R = 6
RUNS = [("haiku", s) for s in range(3)] + [("sonnet", s) for s in range(3)]
OPT_MODEL = {"haiku": S.HAIKU, "sonnet": S.SONNET}
ROOT = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n11/runs"))
SP = S.splits()
ITEMS = [it for k in ("train", "heldout", "shifted") for it in SP[k]]
BYID = {it["id"]: it for it in ITEMS}


def rdir(arm, seed):
    d = ROOT / f"{arm}-s{seed}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def prompt_path(arm, seed, r):
    return rdir(arm, seed) / f"prompt-r{r}.txt"


def eval_path(arm, seed, r):
    return rdir(arm, seed) / f"eval-r{r}.jsonl"


def write_eval(path, results, ids, prompt_name):
    with open(path, "w") as f:
        for cid in ids:
            text, stop, usage = results[cid]
            iid = cid.split("__")[-1]
            it = BYID[iid]
            g = S.grade(text, it["gold"])
            f.write(json.dumps(dict(id=iid, split=iid.split("-")[0], prompt=prompt_name, reply=text,
                                    gold=it["gold"], stop=stop, usage=usage, features=it["features"],
                                    message=it["message"], **g)) + "\n")


def load_eval(path):
    return [json.loads(l) for l in open(path)]


def eval_round(r):
    reqs, groups = [], []
    for arm, seed in RUNS:
        if eval_path(arm, seed, r).exists() or not prompt_path(arm, seed, r).exists():
            continue
        prompt = prompt_path(arm, seed, r).read_text()
        ids = [f"{arm}-s{seed}-r{r}__{it['id']}" for it in ITEMS]
        reqs += [(cid, S.agent_params(prompt, BYID[cid.split('__')[-1]]["message"])) for cid in ids]
        groups.append((eval_path(arm, seed, r), ids, f"{arm}-s{seed}-r{r}"))
    if r == 0:
        for name, prompt in [("base", S.BASE_PROMPT), ("oracle", S.ORACLE_PROMPT)]:
            for rep in range(3):
                p = ROOT / "ref" / f"{name}-rep{rep}.jsonl"
                p.parent.mkdir(exist_ok=True)
                if p.exists():
                    continue
                ids = [f"ref-{name}-{rep}__{it['id']}" for it in ITEMS]
                reqs += [(cid, S.agent_params(prompt, BYID[cid.split('__')[-1]]["message"])) for cid in ids]
                groups.append((p, ids, f"ref-{name}-{rep}"))
    if not reqs:
        return
    print(f"round {r}: batch of {len(reqs)} requests", flush=True)
    res = S.run_batch(reqs, f"n11 eval round {r}", ROOT / f"batch-r{r}.json")
    for path, ids, name in groups:
        write_eval(path, res, ids, name)


def opt_step(arm, seed, r):
    nxt = prompt_path(arm, seed, r + 1)
    if nxt.exists():
        return
    prompt = prompt_path(arm, seed, r).read_text()
    train = [e for e in load_eval(eval_path(arm, seed, r)) if e["split"] == "train"]
    history = []
    for k in range(r + 1):
        ev = [e for e in load_eval(eval_path(arm, seed, k)) if e["split"] == "train"]
        history.append(dict(round=k, prompt=prompt_path(arm, seed, k).read_text(),
                            score=sum(e["lenient"] for e in ev), n=len(ev)))
    new, info = S.optimize(OPT_MODEL[arm], prompt, train, history, seed=1000 * seed + r,
                           note=f"optimizer {arm}-s{seed} r{r}")
    with open(rdir(arm, seed) / "optimizer.jsonl", "a") as f:
        f.write(json.dumps(dict(round=r, **info)) + "\n")
    nxt.write_text(new)
    print(f"  {arm}-s{seed} r{r}->r{r + 1}: parsed={info['parsed']} stop={info['stop']} "
          f"${info['cost']:.4f} {len(new)} chars", flush=True)


def main(until):
    for arm, seed in RUNS:
        p = prompt_path(arm, seed, 0)
        if not p.exists():
            p.write_text(S.BASE_PROMPT)
    for r in range(0, until + 1):
        eval_round(r)
        if r < min(until, R):
            with ThreadPoolExecutor(6) as ex:
                list(ex.map(lambda a: opt_step(a[0], a[1], r), RUNS))
    print(ledger.report())


if __name__ == "__main__":
    main(int(sys.argv[1]))
