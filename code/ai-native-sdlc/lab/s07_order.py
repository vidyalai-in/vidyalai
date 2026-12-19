"""Part 7, from saved transcripts: did the agent write its tests before the code, and did it ever see them fail first?

Reads cc/runs/<part>/<arm>/<cr>-r<rep>-*.jsonl of the runs whose patches are in s07/patches. For each run, in order:
first change under tests/, first change under lendline/, and every pytest run with its result.
Changes made from the shell are found by looking for a write to a path under tests/ or lendline/ in the command.
"""
import collections
import json
import re
from pathlib import Path

import sdlc_lab as L
import cc_run

OUT = L.SDLC / "s07"

def touched(name, inp):
    if name in ("Edit", "Write", "NotebookEdit", "MultiEdit"):
        path = inp.get("file_path", "")
        return {"tests"} if "/tests/" in path else {"code"} if "/lendline/" in path else set()
    if name == "Bash":
        c, out = inp.get("command", ""), set()
        if re.search(r">>?\s*\S*tests/|sed -i.*tests/|tee .*tests/", c) or ("write" in c and re.search(r"['\"]\S*tests/\S+\.py", c)):
            out.add("tests")
        if re.search(r">>?\s*\S*lendline/|sed -i.*lendline/|tee .*lendline/", c) or ("write" in c and re.search(r"['\"]\S*lendline/\S+\.(py|sql)", c)):
            out.add("code")
        return out
    return set()


def events(path):
    calls, out = {}, []
    for line in path.read_text().splitlines():
        e = json.loads(line)
        if e.get("parent_tool_use_id"):
            continue
        message = e.get("message")
        for b in (message.get("content") if isinstance(message, dict) else None) or []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use":
                calls[b["id"]] = b
                for w in sorted(touched(b["name"], b["input"])):
                    out.append((w, b["id"]))
            elif b.get("type") == "tool_result":
                c = calls.get(b.get("tool_use_id"))
                if c and c["name"] == "Bash" and "pytest" in c["input"].get("command", ""):
                    text = b["content"] if isinstance(b["content"], str) else " ".join(x.get("text", "") for x in b["content"] or [])
                    m = re.findall(r"(\d+) (failed|error|errors|passed)\b", text)
                    out.append(("red" if any(k != "passed" for _, k in m) else "green" if m else "unclear", c["id"]))
    return out


if __name__ == "__main__":
    rows = []
    for part in ("s01", "s05", "s06"):
        grades = json.loads((OUT / f"grades-{part}.json").read_text())
        for patch, r in grades.items():
            files = list((cc_run.RUNS / part / r["arm"]).glob(f"{r['task']}-r{r['rep']}-{r['session_id'][:8]}.jsonl"))
            assert len(files) == 1, (patch, files)
            raw = events(files[0])
            ev = [k for k, _ in raw]
            t, c = ev.index("tests") if "tests" in ev else None, ev.index("code") if "code" in ev else None
            first = "none" if t is None or c is None else "same call" if raw[t][1] == raw[c][1] else "tests" if t < c else "code"
            # red between the first test change and the first code change: the test was seen failing before the code existed
            red_first = first == "tests" and "red" in ev[t:c]
            rows.append(dict(part=part, arm=r["arm"], model=r["model"], patch=patch, first=first, red_first=red_first,
                             reds=ev.count("red"), greens=ev.count("green"), unclear=ev.count("unclear"), events=ev))
    (OUT / "order.json").write_text(json.dumps(rows))
    for key in sorted({(r["part"], r["arm"], r["model"]) for r in rows}):
        rs = [r for r in rows if (r["part"], r["arm"], r["model"]) == key]
        print(key, len(rs), dict(collections.Counter(r["first"] for r in rs)), "seen failing first", sum(r["red_first"] for r in rs),
              "never a red run", sum(not r["reds"] for r in rs), "unclear", sum(r["unclear"] for r in rs))
