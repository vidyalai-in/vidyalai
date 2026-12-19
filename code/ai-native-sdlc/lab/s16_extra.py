"""Part 16, added after the first results: totals of the second grading, and what the fix rounds changed. python s16_extra.py -> s16/extra.json

Run s16_lenient.py and s16_fixtests.py first.
"""
import json

import s16_loop as X
import sdlc_lab as L

ARMS = ["oneshot", "intent", "intent-review", "full-build", "full"]
mean = lambda v: sum(v) / len(v) if v else None
out = {}
res = X.rows("results.jsonl")
soft = {(r["arm"], r["task"], r["rep"], r["model"]): r["lenient"] for r in json.loads((X.OUT / "lenient.json").read_text())}
for model in ("haiku", "sonnet"):
    for arm in ARMS:
        rs = [r for r in res if r["arm"] == arm and r["model"] == model]
        if not rs:
            continue
        per = {c: mean([soft.get((arm, c, r["rep"], model), r["grade"]["passed"]) for r in rs if r["task"] == c]) for c in L.HELD}
        out[f"{model} {arm}"] = dict(runs=len(rs), lenient_per_request=per, lenient_per_change=mean([v for v in per.values() if v is not None]),
                                     frozen_without_cr15=mean([mean([r["grade"]["passed"] for r in rs if r["task"] == c]) for c in L.HELD if c != "cr15" and any(r["task"] == c for r in rs)]))
fx = json.loads((X.OUT / "fixtests.json").read_text())
for arm in ("intent-review", "full"):
    for model in ("haiku", "sonnet"):
        n = sum(r["arm"] == arm and r["model"] == model for r in X.rows("reviews.jsonl"))
        f = [r for r in fx if r["arm"] == arm and r["model"] == model]
        out[f"fix rounds {arm} {model}"] = dict(reviews=n, fix_rounds=len(f), app_code_changed=sum(r["code_changed"] for r in f),
                                                with_a_test_that_failed_before=sum(bool(r["fail_before"]) for r in f), such_tests=sum(len(r["fail_before"]) for r in f),
                                                red_after=sum(bool(r["red_after"]) for r in f))
(X.OUT / "extra.json").write_text(json.dumps(out, indent=1))
for k, v in out.items():
    print(k, v)
