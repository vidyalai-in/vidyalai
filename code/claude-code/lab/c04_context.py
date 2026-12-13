"""Part 4 lab: one long session vs a fresh session per bug vs /compact between bugs.

Each "chain" is one repo with several Agentic AI Part 8 bugs reverted into it at once (built by
c04/build_chains.py). The bugs are sent one at a time, in a fixed order, as separate `claude -p` runs:
  long    : bug 1 starts a saved session; each later bug resumes it (--resume <id>)
  fresh   : every bug is a new session in the same, progressively fixed, work dir (the /clear equivalent)
  compact : like long, plus a "/compact" run on the resumed session between bugs
After each bug the work dir is copied to a snapshot and graded with that bug's hidden tests (and every
earlier bug's, to catch interference). Hidden tests never enter the work dir.

Usage:
    python c04_context.py chain REPO ARM REP [MODEL]
    python c04_context.py probe WORKDIR SESSION_ID PROMPT     # e.g. "/context" on a saved session

Every run goes through cc_run.run() (subscription login, isolated config, sandbox on, no network).
cc_run.run() always launches the first run of a session with --no-session-persistence, which makes it
impossible to resume. run_saved() works around that WITHOUT editing cc_run.py: for one call it filters
that flag out of the command line cc_run builds, and pins the session ID with --session-id.
"""

import os
import json
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/a08/scripts"))
import cc_run  # noqa: E402
from tasklib import TASKS, run_pytest  # noqa: E402

PART = "c04"
OUT = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c04"))
CHAINS = OUT / "chains"
RESULTS = OUT / "results.jsonl"

PROMPT = """A user has filed the issue below against this repository ({repo}). Find the cause in the \
library's source code and fix it there, with the smallest change that resolves the issue without breaking \
other behaviour. Hidden tests will check your fix, and any changes you make to existing test files are \
discarded before they run. Do not ask questions: nobody will answer. When you are done, reply with a two- \
or three-sentence summary of the cause and the fix.

<issue>
{issue}
</issue>"""


WARMUP = """Before we fix anything, get to know this codebase. Read every Python file under {pkg}/ and \
tests/ in full with the Read tool, then reply with a one-paragraph overview of the architecture. Don't change \
any files."""


def run_saved(prompt, workdir, session_id, **kw):
    """cc_run.run() for the FIRST run of a session that must be resumable later."""
    real = subprocess.run

    def patched(cmd, *a, **k):
        if isinstance(cmd, list) and cmd[:2] == ["claude", "-p"]:
            cmd = [c for c in cmd if c != "--no-session-persistence"]
        return real(cmd, *a, **k)

    subprocess.run = patched  # cc_run uses the same module object
    try:
        return cc_run.run(prompt, workdir, extra_args=["--session-id", session_id], **kw)
    finally:
        subprocess.run = real


def requests(transcript):
    """One usage record per API request of the main conversation, in order (stream-json repeats a
    message's usage on each content block, so dedupe by message id)."""
    seen, out = set(), []
    for e in events(transcript):
        if e.get("type") != "assistant" or e.get("parent_tool_use_id"):
            continue
        m = e.get("message", {})
        if m.get("id") in seen:
            continue
        seen.add(m.get("id"))
        u = m.get("usage", {})
        out.append(dict(input=u.get("input_tokens", 0), cache_read=u.get("cache_read_input_tokens", 0),
                        cache_write=u.get("cache_creation_input_tokens", 0),
                        output=u.get("output_tokens", 0), cache_creation=u.get("cache_creation")))
    return out


def events(transcript):
    """Parse a saved stream-json transcript. cc_run's email redaction can turn an escaped newline
    before a decorator ("\\n@dataclass") into an invalid "\\<email>" escape; repair that first."""
    out = []
    for line in Path(transcript).read_text().splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            try:
                out.append(json.loads(line.replace("\\<email>", "<email>")))
            except json.JSONDecodeError:
                out.append({"type": "unparsed"})
    return out


def run_cost(res):
    """This run's own list-price estimate. On a resumed session total_cost_usd and modelUsage are
    cumulative for the whole session; model_usage_since_last_result is the per-run delta."""
    d = res.get("model_usage_since_last_result")
    if d is not None:
        return sum(m.get("costUSD", 0) for m in d.values())
    return res.get("total_cost_usd")


def ctx(u):
    return u["input"] + u["cache_read"] + u["cache_write"]


def result_event(transcript):
    for e in reversed(events(transcript)):
        if e.get("type") == "result":
            return e
    return {}


def grade(workdir, t):
    """Grade one chain task on a snapshot copy of the work dir (hidden tests restored there only)."""
    d = Path(tempfile.mkdtemp(dir=OUT / "tmp"))
    try:
        shutil.copytree(workdir, d, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git"))
        for f in (TASKS / t["id"] / "hidden").rglob("*"):
            if f.is_file():
                shutil.copy2(f, d / f.relative_to(TASKS / t["id"] / "hidden"))
        res = run_pytest(t, d, t["test_files"])
        f2p = sum(res.get(x) == "PASSED" for x in t["f2p"])
        bad = [x for x in t["p2p"] if res.get(x) != "PASSED"]
        return dict(resolved=bool(res) and f2p == len(t["f2p"]) and not bad, f2p_pass=f2p,
                    f2p_total=len(t["f2p"]), p2p_fail=len(bad))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def call(fn, *a, **kw):
    """Run, waiting out rate/usage limits (5-minute waits, at most 4) instead of retrying fast."""
    for attempt in range(5):
        rec = fn(*a, **kw)
        if rec.get("sandbox_enabled") is not True or rec.get("sandbox_warning"):
            raise RuntimeError(f"sandbox not enabled: {rec.get('sandbox_enabled')}")
        txt = (rec.get("result_text") or "").lower()
        if rec.get("is_error") and ("limit" in txt or "overloaded" in txt or "rate" in txt):
            print(f"  limit/overload ({rec.get('subtype')}): {txt[:120]!r}; waiting 5 min", flush=True)
            time.sleep(300)
            continue
        return rec
    raise RuntimeError("limits persisted for 20+ minutes")


def log(rec):
    with open(RESULTS, "a") as f:
        f.write(json.dumps({k: v for k, v in rec.items() if k != "result_text"}) + "\n")


def run_chain(repo, arm, rep, model="claude-haiku-5-5"):
    chain = json.loads((CHAINS / repo / "chain.json").read_text())
    ts = chain["tasks"]
    wd = cc_run.new_workdir(f"c04-{repo}-{arm}", CHAINS / repo / "base")
    sid = str(uuid.uuid4()) if arm in ("long", "compact", "heavy") else None
    common = dict(part=PART, model=model, rep=rep)
    if arm == "heavy":  # a "kitchen-sink" session: a big unrelated read first, then the bugs, resumed
        w = call(run_saved, WARMUP.format(pkg=chain["tasks"][0]["src_files"][0].split("/")[0]), wd, sid,
                 arm="heavy", task=f"{repo}-warmup", **common)
        reqs = requests(w["transcript"])
        w.update(kind="warmup", chain=repo, step=-1, n_requests=len(reqs), ctx_max=max(map(ctx, reqs)),
                 run_cost=run_cost(result_event(w["transcript"])), chain_session=sid, workdir=str(wd))
        log(w)
        print(f"{repo} heavy warmup: requests={len(reqs)} ctx_max={w['ctx_max']} ${w['run_cost']:.4f}", flush=True)
    for i, t in enumerate(ts):
        p = PROMPT.format(repo=repo, issue=t["issue"].strip())
        tag = f"{repo}-{i}"
        if arm == "fresh":
            rec = call(cc_run.run, p, wd, arm=f"fresh", task=tag, **common)
        elif i == 0 and arm != "heavy":
            rec = call(run_saved, p, wd, sid, arm=arm, task=tag, **common)
        else:
            rec = call(cc_run.run, p, wd, arm=arm, task=tag, extra_args=["--resume", sid], **common)
        reqs = requests(rec["transcript"])
        res = result_event(rec["transcript"])
        g = grade(wd, t)
        earlier = {u["id"]: grade(wd, u)["resolved"] for u in ts[:i]}
        rec.update(kind="bug", chain=repo, step=i, task_id=t["id"], resolved=g["resolved"], grade=g,
                   earlier_resolved=earlier, n_requests=len(reqs),
                   ctx_first=ctx(reqs[0]) if reqs else None, ctx_last=ctx(reqs[-1]) if reqs else None,
                   ctx_max=max(map(ctx, reqs)) if reqs else None,
                   cache_creation=(res.get("usage") or {}).get("cache_creation"),
                   run_cost=run_cost(res), since=res.get("model_usage_since_last_result"),
                   chain_session=sid, workdir=str(wd))
        log(rec)
        print(f"{repo} {arm} r{rep} bug{i} {t['id']:28s} resolved={g['resolved']} turns={rec['num_turns']} "
              f"ctx_first={rec['ctx_first']} ctx_max={rec['ctx_max']} ${rec['run_cost'] or 0:.4f} "
              f"{rec['wall_s']}s {rec['subtype']} earlier={earlier}", flush=True)
        if arm == "compact" and i < len(ts) - 1:
            c = call(cc_run.run, "/compact", wd, arm="compact-op", task=f"{tag}-compact",
                     extra_args=["--resume", sid], **common)
            ev = events(c["transcript"])
            cres = result_event(c["transcript"])
            meta = next((e.get("compact_metadata") for e in ev if e.get("subtype") == "compact_boundary"), None)
            c.update(kind="compact", chain=repo, step=i, chain_session=sid, compact_metadata=meta,
                     run_cost=run_cost(cres), since=cres.get("model_usage_since_last_result"))
            log(c)
            print(f"  /compact: ${c['run_cost'] or 0:.4f} {c['subtype']} "
                  f"pre={meta and meta.get('pre_tokens')} post={meta and meta.get('post_tokens')}", flush=True)
    final = {t["id"]: grade(wd, t)["resolved"] for t in ts}
    log(dict(kind="final", part=PART, chain=repo, arm=arm, rep=rep, model=model, final_resolved=final,
             workdir=str(wd), chain_session=sid))
    print(f"FINAL {repo} {arm} r{rep}: {final}", flush=True)
    return wd, sid


if __name__ == "__main__":
    (OUT / "tmp").mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[1]
    if cmd == "chain":
        run_chain(sys.argv[2], sys.argv[3], int(sys.argv[4]), *(sys.argv[5:6] or []))
    elif cmd == "probe":
        wd, sid, prompt = sys.argv[2], sys.argv[3], sys.argv[4]
        rec = call(cc_run.run, prompt, wd, part=PART, arm="probe", task="probe-" + prompt.split()[0].strip("/"),
                   extra_args=["--resume", sid, "--fork-session"])
        print(json.dumps({k: rec[k] for k in ("subtype", "num_turns", "total_cost_usd", "input_tokens",
                                               "cache_read", "cache_write", "output_tokens")}))
        print(rec["result_text"])
