"""One seed of the n15 demo: python run.py <seed> [arms,comma] -> appends to runs/seed<seed>.jsonl"""
import os
import json, sys, time
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import continual as C

seed = int(sys.argv[1]); R = 8; DAYS = 4; STEPS = int(sys.argv[3]) if len(sys.argv) > 3 else 300
LR = float(sys.argv[4]) if len(sys.argv) > 4 else 2e-3
arms = (sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else "base,same,expand,same_dream,expand_dream,sleep,sleep_old,joint").split(",")
out = f"runs/seed{seed}.jsonl"
m, tok = C.load()
web = []
for l in open(os.path.expanduser("~/.cache/vidyalai-scratch/n03/data/fineweb_sample.jsonl")):
    t = json.loads(l)["text"]
    if len(tok(t).input_ids) >= 256: web.append(t)
    if len(web) == 200: break
days = C.make_days(seed, DAYS); allf = [f for d in days for f in d]

def measure(arm, day, t0, extra=None):
    r = {"seed": seed, "arm": arm, "after_day": day, "secs": round(time.time() - t0, 1),
         "qa": [sum(C.recall(m, tok, d, C.QA_FORM)) for d in days],
         "new_wording": [sum(C.recall(m, tok, d, C.TEST_FORM)) for d in days],
         "n_per_day": len(days[0]), "ppl": round(C.perplexity(m, tok, web), 3)} | (extra or {})
    print(json.dumps(r), flush=True); open(out, "a").write(json.dumps(r) + "\n")

def frac_known(dreams):
    keys = {C.TRAIN_FORMS[j].format(n=n, a=a, v=v) for n, a, v in allf for j in (0, 1)}
    by = [len({t for t in dreams if t in set(C.fact_texts(d))}) for d in days]
    return {"dreams_exact_facts": sum(t in keys for t in dreams) / len(dreams), "facts_lines_seen_by_day": by}

for arm in arms:
    C.clear(m); t0 = time.time()
    if arm == "base": measure(arm, 0, t0); continue
    if arm == "joint":
        i = C.add_branch(m, R * DAYS)
        C.train(m, tok, i, C.fact_texts(allf), lr=LR, steps=STEPS * DAYS, seed=seed); measure(arm, DAYS, t0); continue
    if arm in ("same", "same_dream"): i = C.add_branch(m, R * DAYS)
    for d, facts in enumerate(days):
        s = seed * 100 + d; new = C.fact_texts(facts); ex = None
        if arm == "sleep_old":                                         # as sleep, but the old half is taught by the pre-wake model
            prev = C.dream(m, tok, 3072, s + 50) if d else []
            fast = C.add_branch(m, R)
            C.train(m, tok, fast, new, lr=LR, steps=STEPS, seed=s)
            dr = C.dream(m, tok, 3072, s); ex = frac_known(dr)
            slow = C.add_branch(m, R); old = [True] * fast
            C.train(m, tok, slow, dr, old=prev, lr=LR, steps=STEPS, seed=s, bs=16 if prev else 32,
                    teacher=(old + [True, False], old + [False, True], old + [False, False]))
            C.drop_branch(m, fast); C.set_on(m, old + [True])
        elif arm == "sleep":
            fast = C.add_branch(m, R)                                  # wake: fast memory learns the day
            C.train(m, tok, fast, new, lr=LR, steps=STEPS, seed=s)
            dr = C.dream(m, tok, 3072, s); ex = frac_known(dr)         # teacher (old + fast) writes text
            slow = C.add_branch(m, R)                                  # sleep: unlock a new branch
            old = [True] * fast
            C.train(m, tok, slow, dr, lr=LR, steps=STEPS, bs=32, seed=s, teacher=(old + [True, False], old + [False, True]))
            C.drop_branch(m, fast); C.set_on(m, old + [True])          # reset the fast memory
        else:
            dr = C.dream(m, tok, 3072, s) if arm.endswith("dream") and d else []
            if dr: ex = frac_known(dr)
            if arm.startswith("expand"): i = C.add_branch(m, R)
            C.train(m, tok, i, new, old=dr, lr=LR, steps=STEPS, seed=s)
        measure(arm, d + 1, t0, ex)
