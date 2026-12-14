"""Part 7 (c07) lab: subagents in Claude Code, measured.

Experiment 1, codebase Q&A on the hard set's sqlglot and SymPy checkouts (12 questions with
script-computed answers, ../c07/questions.json from ../c07/ground_truth.py). Arms:
  default    plain question; Claude may delegate on its own
  explore    same question + "Use the Explore subagent for the searching and reading ..."
  nosub      plain question with the Agent tool denied (permissions.deny: ["Agent"], as sub-agents.md documents)

Experiment 2, the hard set's bug fixes (hard_tasks.py) with Part 2's full-issue prompt and settings:
  plain      Part 2's "full" arm exactly (c02_workflow.prompt_for(task, "full"), c02_workflow.settings())
  reviewer   the same + a project subagent in .claude/agents/reviewer.md + a sentence asking Claude to have
             it review the diff before finishing

Every run goes through cc_run.run() (subscription login, isolated config, sandbox on, no network).
Written for this article by the AI writing agent.

Usage:
  python c07_subagents.py qa ARMS REPS [--model M] [--ids S1,Y2] [--workers 2]
  python c07_subagents.py fix ARMS REPS [--ids ...] [--workers 2]
  python c07_subagents.py show TRANSCRIPT
"""

import json
import random
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cc_run  # noqa: E402
import c02_workflow as c02  # noqa: E402
import hard_tasks as ht  # noqa: E402

PART = "c07"
OUT = cc_run.ROOT / "c07"
QA_RESULTS = OUT / "qa_results.jsonl"
FIX_RESULTS = OUT / "fix_results.jsonl"
QUESTIONS = json.loads((OUT / "questions.json").read_text())
_lock = threading.Lock()

QA_PROMPT = """Answer this question about the {repo} repository in the current directory. Read the code to \
find the answer; you may also run Python (the package is importable). Do not modify any files.

Question: {q}

End your reply with one line in the form `ANSWER: <your answer>`."""
EXPLORE = "\n\nUse the Explore subagent for the searching and reading, then answer from its report."

REVIEW = ("\n\nBefore you finish, have the reviewer subagent review your diff against the issue, "
          "and fix any real problem it finds.")
REVIEWER_MD = """---
name: reviewer
description: Reviews an uncommitted bug-fix diff against the issue it should fix. Use before finishing a fix.
tools: Read, Grep, Glob, Bash
---

You review a bug fix with fresh eyes. You have not seen the conversation that produced it, so the
task message must give you the issue text; if it doesn't, say so.

1. Run `git diff` (and `git status` for new files) to see the change.
2. Check the diff against every case, rule, name and error message the issue states. Look for cases
   the fix misses, behaviour it breaks, and changes the issue did not ask for.
3. Run only the test files that cover the changed code, by path. Never run the whole test suite.

Do not edit any files. Reply with a verdict line, `VERDICT: approve` or `VERDICT: changes needed`,
then each problem with the file, the line and a concrete fix. Keep the report under 300 words.
"""


def _sandbox_deny():
    s = json.loads(cc_run.SANDBOX_SETTINGS.read_text().replace("{HOME}", str(Path.home())))
    return list(s["permissions"]["deny"])


def qa_settings(arm):
    """Allow Bash (commands still run inside the sandbox) and give every run a unique settings JSON.
    The nosub arm adds Agent to the deny list; cc_run merges `permissions` one level deep, so the
    sandbox settings' deny rules are repeated here to keep them."""
    s = {"permissions": {"allow": ["Bash"]}, "env": {"C07_RUN_ID": uuid.uuid4().hex[:12]}}
    if arm == "nosub":
        s["permissions"]["deny"] = _sandbox_deny() + ["Agent"]
    return s


def qa_prompt(q, arm):
    p = QA_PROMPT.format(repo=q["repo"], q=q["q"])
    return p + EXPLORE if arm == "explore" else p


def qa_env(wd):
    return {**ht.dev_env(wd), "PYTHONPATH": str(wd)}


# ----------------------------------------------------------------------------------------------
# transcript analysis

def events(path):
    for line in Path(path).read_text().splitlines():
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            pass


def analyse(transcript):
    """Main-thread requests (parent_tool_use_id null, one usage per message id), subagent calls and
    the tool calls made inside them, and the result event's totals."""
    main, sub_msgs, sub_text = {}, {}, {}
    agent_calls, main_tools, sub_tools = [], [], []
    results, init = [], {}
    for e in events(transcript):
        t = e.get("type")
        if t == "system" and e.get("subtype") == "init" and not init:
            init = e
        elif t == "result":
            results.append(e)
        elif t == "assistant":
            m = e.get("message", {})
            parent = e.get("parent_tool_use_id")
            store = main if parent is None else sub_msgs.setdefault(parent, {})
            if m.get("id") and m.get("usage"):
                store[m["id"]] = m["usage"]
            for b in m.get("content", []):
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "text" and parent is not None:
                    sub_text[parent] = b.get("text") or ""
                if b.get("type") == "tool_use":
                    if parent is None:
                        main_tools.append(b["name"])
                        if b["name"] in ("Task", "Agent"):
                            agent_calls.append({"id": b["id"], **{k: b["input"].get(k) for k in
                                                ("subagent_type", "description", "run_in_background", "model")},
                                                "prompt_chars": len(b["input"].get("prompt") or "")})
                    else:
                        sub_tools.append((parent, b["name"], json.dumps(b.get("input"))[:300]))

    def ctx(u):
        return (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + \
            (u.get("cache_creation_input_tokens") or 0)

    # Each result event's `usage` covers the main thread's requests since the previous result; subagent
    # requests are in modelUsage only. A background subagent's report arrives as a second turn with its
    # own result event, so main-thread usage is summed over all result events.
    main_use = {k: sum((r.get("usage") or {}).get(f) or 0 for r in results) for k, f in
                (("input", "input_tokens"), ("output", "output_tokens"), ("cache_read", "cache_read_input_tokens"),
                 ("cache_write", "cache_creation_input_tokens"))}
    last = results[-1] if results else {}
    mu = last.get("modelUsage") or {}
    total = {k: sum((v or {}).get(f) or 0 for v in mu.values()) for k, f in
             (("input", "inputTokens"), ("output", "outputTokens"), ("cache_read", "cacheReadInputTokens"),
              ("cache_write", "cacheCreationInputTokens"))}
    main_req = list(main.values())
    for a in agent_calls:
        a["report_chars"] = len(sub_text.get(a["id"], ""))
        a["n_tool_calls"] = sum(1 for p, _, _ in sub_tools if p == a["id"])
        reqs = list(sub_msgs.get(a["id"], {}).values())
        a["requests"] = len(reqs)
        a["input_tokens"] = sum(ctx(u) for u in reqs)
        a["first_request"] = reqs[0] if reqs else None
        a["peak_context"] = max((ctx(u) for u in reqs), default=0)
    return dict(
        agents_available=init.get("agents"), tools_available=init.get("tools"),
        n_results=len(results), turns=sum(r.get("num_turns") or 0 for r in results),
        main_requests=len(main_req),
        main=main_use, main_tokens=sum(main_use.values()),
        main_peak_context=max((ctx(u) for u in main_req), default=0),
        main_final_context=ctx(main_req[-1]) if main_req else 0,
        main_tool_calls=len(main_tools), main_tool_names=main_tools,
        agent_calls=agent_calls, n_agent_calls=len(agent_calls),
        sub_tool_calls=len(sub_tools), sub_tools=sub_tools[:60],
        sub_requests=sum(len(v) for v in sub_msgs.values()),
        total=total, total_tokens=sum(total.values()), models=sorted(mu),
        model_costs={m: (v or {}).get("costUSD") for m, v in mu.items()},
        cost=last.get("total_cost_usd"),
        subagent_stats=last.get("subagent_stats"),
        result_text=last.get("result") or "",
    )


# ----------------------------------------------------------------------------------------------
# grading

def _norm(s):
    s = re.sub(r"\s+", " ", s.strip().strip("*").strip().rstrip(".;:").strip("`").strip().strip("'\"").strip())
    return s.lower()


def _items(s):
    s = re.sub(r"[\[\](){}`]", "", s)
    return [_norm(x) for x in re.split(r",|\n| and ", s) if _norm(x)]


def answer_line(text):
    m = re.findall(r"ANSWER:\s*(.+)", text or "")
    return m[-1].strip().strip("*").strip() if m else None


def grade(q, text):
    a = answer_line(text)
    if a is None:
        return {"answered": False, "correct": False, "answer": None}
    truth, kind = q["answer"], q["kind"]
    g = {"answered": True, "answer": a[:500]}
    if kind == "set":
        got = set(_items(a))
        best = None
        for t in [truth] + ([q["answer_alt"]] if q.get("answer_alt") else []):   # alt: lambda-assigned methods
            want = {x.lower() for x in t}
            cand = dict(correct=got == want, missing=sorted(want - got), extra=sorted(got - want),
                        jaccard=round(len(got & want) / len(got | want), 3) if got | want else 1.0)
            if best is None or (cand["correct"], cand["jaccard"]) > (best["correct"], best["jaccard"]):
                best = cand
        g.update(best)
    elif kind == "seq":
        got, want = _items(a), [str(x).lower() for x in truth]
        g.update(correct=got == want, missing=sorted(set(want) - set(got)), extra=sorted(set(got) - set(want)))
    elif kind == "exact":
        g.update(correct=_norm(a) == _norm(truth))
    elif kind == "name":
        g.update(correct=_norm(a).split(".")[-1].rstrip("()") == truth.lower())
    elif kind == "count":
        nums = re.findall(r"\d+", a)
        g.update(correct=bool(nums) and int(nums[0]) == truth)
    elif kind == "pairs":   # "name=value" pairs; score = share of the truth's pairs given correctly
        got = {}
        for item in re.split(r"[,;\n]", a):
            k, sep, v = item.partition("=")
            if sep and _norm(k) not in ("", "''", '""'):   # the base Dialect is registered under ""
                got[_norm(k)] = _norm(v).split(".")[-1]
        want = {k.lower(): str(v).lower() for k, v in truth.items()}
        right = sum(1 for k, v in want.items() if got.get(k) == v)
        g.update(correct=right == len(want) and set(got) == set(want), score=round(right / len(want), 3),
                 wrong=sorted(k for k in want if got.get(k) != want[k]), extra=sorted(set(got) - set(want)))
    else:   # "x; y" answers: name+set, name+value, count+name
        left, _, right = a.partition(";")
        t0, t1 = truth
        ok0 = _norm(left).split(".")[-1].rstrip("()") == str(t0).lower()
        if kind == "name+set":
            got = set(_items(right))
            ok1 = got == {x.lower() for x in t1}
        elif kind == "name+value":
            try:
                ok1 = abs(float(_norm(right)) - float(t1)) < 1e-9
            except ValueError:
                ok1 = False
        else:  # count+name
            ok1 = _norm(right) == str(t1).lower()
        g.update(correct=ok0 and ok1, part0=ok0, part1=ok1)
    return g


# ----------------------------------------------------------------------------------------------
# experiment 1: Q&A

def check_isolation(rec):
    if rec.get("sandbox_enabled") is not True or rec.get("sandbox_warning") or \
            rec.get("api_key_source") not in (None, "none"):
        raise RuntimeError(f"isolation check failed: sandbox={rec.get('sandbox_enabled')} "
                           f"key={rec.get('api_key_source')}")


def run_qa(q, arm, rep=0, model="claude-haiku-5-5", note=""):
    ht.ensure_venv()
    wd = cc_run.new_workdir(f"qa-{q['repo']}", q["base"])
    try:
        rec = cc_run.run(qa_prompt(q, arm), wd, PART, f"qa_{arm}", model=model, task=q["id"], rep=rep,
                         settings=qa_settings(arm), env_extra=qa_env(wd), note=note)
        check_isolation(rec)
        changed = subprocess.run(["git", "-C", str(wd), "status", "--porcelain"], capture_output=True,
                                 text=True).stdout
        row = dict(qid=q["id"], repo=q["repo"], arm=arm, rep=rep, model=model, grade=grade(q, analyse(rec["transcript"])["result_text"]),
                   files_changed=changed[:2000],
                   rec={k: v for k, v in rec.items() if k not in ("result_text",)},
                   **analyse(rec["transcript"]))
        with _lock, open(QA_RESULTS, "a") as f:
            f.write(json.dumps(row) + "\n")
        return row
    finally:
        shutil.rmtree(wd, ignore_errors=True)


# ----------------------------------------------------------------------------------------------
# experiment 2: hard-set fixes with and without a reviewer subagent

def fix_workdir(task, arm):
    wd = ht.task_workdir(task["id"])
    if arm == "reviewer":
        (wd / ".claude" / "agents").mkdir(parents=True, exist_ok=True)
        (wd / ".claude" / "agents" / "reviewer.md").write_text(REVIEWER_MD)
        g = ["git", "-C", str(wd), "-c", "user.name=lab", "-c", "user.email=lab@example.invalid"]
        subprocess.run(g + ["add", "-A"], check=True)
        subprocess.run(g + ["commit", "-qm", "add reviewer subagent"], check=True)
    return wd


def run_fix(task, arm, rep=0, model="claude-haiku-5-5"):
    ht.ensure_venv()
    wd = fix_workdir(task, arm)
    try:
        prompt = c02.prompt_for(task, "full") + (REVIEW if arm == "reviewer" else "")
        rec = cc_run.run(prompt, wd, PART, f"fix_{arm}", model=model, task=task["id"], rep=rep,
                         settings=c02.settings(), env_extra=ht.dev_env(wd))
        check_isolation(rec)
        diff = c02.diff(wd)          # before grading: grading copies the hidden tests in
        g = ht.grade(task, wd)
        row = dict(task=task["id"], arm=arm, rep=rep, model=model, grade=g, resolved=g["resolved"],
                   diff=diff,
                   rec={k: v for k, v in rec.items() if k not in ("result_text",)},
                   **analyse(rec["transcript"]))
        with _lock, open(FIX_RESULTS, "a") as f:
            f.write(json.dumps(row) + "\n")
        return row
    finally:
        shutil.rmtree(wd, ignore_errors=True)


# ----------------------------------------------------------------------------------------------

def _done(path, keys):
    if not path.exists():
        return set()
    return {tuple(r[k] for k in keys) for r in map(json.loads, path.read_text().splitlines())}


def batch(kind, arms, reps, model="claude-haiku-5-5", ids=None, workers=2, seed=7):
    OUT.mkdir(parents=True, exist_ok=True)
    if kind == "qa":
        items = [q for q in QUESTIONS if not ids or q["id"].split("-")[0] in ids]
        seen = _done(QA_RESULTS, ("qid", "arm", "rep", "model"))
        jobs = [(q, a, r) for r in range(reps) for q in items for a in arms if (q["id"], a, r, model) not in seen]
    else:
        items = [t for t in ht.load_tasks() if not ids or t["id"] in ids]
        seen = _done(FIX_RESULTS, ("task", "arm", "rep", "model"))
        jobs = [(t, a, r) for r in range(reps) for t in items for a in arms if (t["id"], a, r, model) not in seen]
    random.Random(seed).shuffle(jobs)
    print(f"{len(jobs)} runs to do", flush=True)
    stop = threading.Event()

    def one(ij):
        i, (x, a, r) = ij
        if stop.is_set():
            return
        if i < workers:
            time.sleep(10 * i)
        try:
            if kind == "qa":
                row = run_qa(x, a, r, model=model)
                print(f"{x['id']:22s} {a:8s} r{r} correct={row['grade']['correct']} agents={row['n_agent_calls']} "
                      f"main={row['main_tokens']} total={row['total_tokens']} ${cc_run.cost_of(row['rec']):.4f} "
                      f"{row['rec']['wall_s']}s {row['rec']['subtype']}", flush=True)
            else:
                row = run_fix(x, a, r, model=model)
                print(f"{x['id']:36s} {a:8s} r{r} resolved={row['resolved']} agents={row['n_agent_calls']} "
                      f"turns={row['rec']['num_turns']} ${cc_run.cost_of(row['rec']):.4f} {row['rec']['wall_s']}s "
                      f"{row['rec']['subtype']}", flush=True)
        except Exception as e:
            print(f"{x['id']} {a} r{r} ERROR {e}", flush=True)
            if "isolation" in str(e) or "cap" in str(e):
                stop.set()

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(one, enumerate(jobs)))


def show(transcript):
    a = analyse(transcript)
    print(json.dumps({k: v for k, v in a.items() if k not in ("tools_available",)}, indent=1)[:6000])


if __name__ == "__main__":
    args = sys.argv[1:]

    def opt(name, default=None):
        return args[args.index(name) + 1] if name in args else default

    if args[0] in ("qa", "fix"):
        batch(args[0], args[1].split(","), int(args[2]), model=opt("--model", "claude-haiku-5-5"),
              ids=opt("--ids").split(",") if opt("--ids") else None, workers=int(opt("--workers", 2)))
    elif args[0] == "show":
        show(args[1])
