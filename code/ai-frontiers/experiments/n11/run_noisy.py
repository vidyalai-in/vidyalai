"""Noisy-key arm: same loop as run.py, but 6 of the 40 train answers carry a deliberate labeling error
(one field: date +7 days, start +60 min, or duration doubled), chosen with a fixed seed. The optimizer sees
and is scored against the noisy key; train is also scored against the clean key; held-out and shifted
keys are clean. Usage: python run_noisy.py <until_round>"""
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import run as R
import selfimprove as S

R.RUNS = [("haiku-noisy", s) for s in range(3)] + [("sonnet-noisy", s) for s in range(3)]
R.OPT_MODEL = {"haiku-noisy": S.HAIKU, "sonnet-noisy": S.SONNET}

rng = random.Random(4404)
NOISY = {}
for it in rng.sample(R.SP["train"], 6):
    f = it["gold"].split("|")
    kind = rng.choice(["date", "time", "dur"])
    if kind == "date":
        f[1] = (date.fromisoformat(f[1]) + timedelta(days=7)).isoformat()
    elif kind == "time":
        h, m = map(int, f[2].split(":"))
        f[2] = f"{h + 1:02d}:{m:02d}"
    else:
        f[3] = str(int(f[3]) * 2)
    NOISY[it["id"]] = dict(clean=it["gold"], noisy="|".join(f), kind=kind)
json.dump(NOISY, open(R.ROOT / "noisy-key.json", "w"), indent=1)

_orig_write = R.write_eval


def write_eval(path, results, ids, prompt_name):
    if "noisy" not in prompt_name:
        return _orig_write(path, results, ids, prompt_name)
    with open(path, "w") as f:
        for cid in ids:
            text, stop, usage = results[cid]
            iid = cid.split("__")[-1]
            it = R.BYID[iid]
            gold = NOISY[iid]["noisy"] if iid in NOISY else it["gold"]
            g = S.grade(text, gold)
            gc = S.grade(text, it["gold"])
            f.write(json.dumps(dict(id=iid, split=iid.split("-")[0], prompt=prompt_name, reply=text, gold=gold,
                                    clean_gold=it["gold"], noisy=iid in NOISY, strict_clean=gc["strict"],
                                    lenient_clean=gc["lenient"], stop=stop, usage=usage, features=it["features"],
                                    message=it["message"], **g)) + "\n")


R.write_eval = write_eval
_orig_eval_round = R.eval_round


def eval_round(r):
    # same as run.eval_round but with its own batch-state file and no reference prompts
    reqs, groups = [], []
    for arm, seed in R.RUNS:
        if R.eval_path(arm, seed, r).exists() or not R.prompt_path(arm, seed, r).exists():
            continue
        prompt = R.prompt_path(arm, seed, r).read_text()
        ids = [f"{arm}-s{seed}-r{r}__{it['id']}" for it in R.ITEMS]
        reqs += [(cid, S.agent_params(prompt, R.BYID[cid.split('__')[-1]]["message"])) for cid in ids]
        groups.append((R.eval_path(arm, seed, r), ids, f"{arm}-s{seed}-r{r}"))
    if not reqs:
        return
    print(f"noisy round {r}: batch of {len(reqs)} requests", flush=True)
    res = S.run_batch(reqs, f"n11 noisy eval round {r}", R.ROOT / f"batch-noisy-r{r}.json")
    for path, ids, name in groups:
        write_eval(path, res, ids, name)


R.eval_round = eval_round
if __name__ == "__main__":
    print(json.dumps(NOISY, indent=1))
    R.main(int(sys.argv[1]))
