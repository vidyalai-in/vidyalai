"""Part 11 (c11): what --max-budget-usd and --max-turns do to a headless review, and what /code-review
prints in -p without --json-schema. A handful of Haiku runs through cc_run.run(); same PRs and prompt
as c11_review's `tests` arm."""

import os
import json
import sys
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '.'))
import cc_run  # noqa: E402
import hard_tasks  # noqa: E402
import c11_review as r  # noqa: E402

OUT = r.OUT / "guards.jsonl"


def last_result(transcript):
    res = None
    for line in Path(transcript).read_text().splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "result":
            res = e
    return res or {}


def guard_run(tid, label, extra, arm="tests", prompt=None):
    variant = "planted" if tid in r.PLANTS else "clean"
    wd = r.build(tid, variant)
    m = r.meta(tid)
    args = list(extra)
    if prompt is None:
        files = " ".join(m["test_files"])
        prompt = r.PROMPT.format(title=m["title"], tests=r.TESTS_LINE.format(files=files), diff=r.pr_diff(wd))
        args += ["--json-schema", json.dumps(r.SCHEMA), "--tools", "Read,Grep,Glob,Bash"]
    rec = cc_run.run(prompt, wd, part=r.PART, arm=f"guard-{label}", task=tid, settings=r.settings(True),
                     permission_mode="dontAsk", extra_args=args, env_extra=hard_tasks.dev_env(wd))
    res = last_result(rec["transcript"])
    row = dict(task=tid, label=label, extra=extra, sandbox=rec["sandbox_enabled"], subtype=res.get("subtype"),
               is_error=res.get("is_error"), num_turns=res.get("num_turns"), total_cost_usd=res.get("total_cost_usd"),
               usage=res.get("usage"), errors=res.get("errors"), has_structured="structured_output" in res and
               res.get("structured_output") is not None, structured=res.get("structured_output"),
               result=(res.get("result") or "")[:3000], tool_calls=rec["tool_calls"], wall_s=rec["wall_s"],
               transcript=rec["transcript"])
    with open(OUT, "a") as f:
        f.write(json.dumps(row) + "\n")
    r.remove(wd)
    return row


if __name__ == "__main__":
    tid = "sqlglot-tsql-extract-dow-doy"
    for label, extra in (("budget-0.002", ["--max-budget-usd", "0.002"]), ("turns-2", ["--max-turns", "2"])):
        row = guard_run(tid, label, extra)
        print(label, {k: row[k] for k in ("sandbox", "subtype", "is_error", "num_turns", "total_cost_usd",
                                          "has_structured", "tool_calls", "wall_s")}, row["result"][:300])
    row = guard_run("toolz-dissoc-factory", "skill-noschema", [], prompt="/code-review low main...HEAD")
    print("skill-noschema", {k: row[k] for k in ("sandbox", "subtype", "num_turns", "total_cost_usd", "tool_calls")})
    print(row["result"][:1500])
