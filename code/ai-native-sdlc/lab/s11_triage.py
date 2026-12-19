"""Part 11, demo 3: ask a read-only Claude Code run what broke a CI run. Usage: s11_triage.py run <book> <arm> <model> <rep> [case ...]
Arms: log = the failed log only; repo = log, the pull request's diff and the code; rerun = repo plus the results of three more runs."""
import hashlib, json, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path.home() / ".cache/vidyalai-scratch/cc/lab"))
import cc_run
from s11_cases import CASES
T = Path.home() / ".cache/vidyalai-scratch/sdlc/s11/triage"
MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5"}
SCHEMA = {"type": "object", "required": ["verdict", "cause", "evidence", "next_step"], "properties": {
    "verdict": {"enum": ["change", "flaky", "environment", "unclear"]}, "cause": {"type": "string"}, "evidence": {"type": "string"}, "next_step": {"type": "string"}}}
PROMPT = """A CI run on a pull request failed. {files}
Find out what broke it. Change nothing.

verdict is one of:
- change: the pull request broke it, even if the failure doesn't happen on every run
- flaky: the failing test gives different results on the same code, and the pull request isn't the reason
- environment: neither the code nor a test is at fault, for example the network, a package server or the build machine
- unclear: what you were given doesn't settle it

cause: one or two sentences. evidence: the line or lines that show it, quoted. next_step: what a person should do now, in one sentence."""
FILES = {"log": "`ci.log` is the log of the failed steps.",
         "repo": "`ci.log` is the log of the failed steps, `change.diff` is the pull request, and `code/` is the repository with the pull request applied.",
         "rerun": "`ci.log` is the log of the failed steps, `change.diff` is the pull request, and `code/` is the repository with the pull request applied. `reruns.txt` has the results of running the same commit again."}

def sh(*a): return subprocess.run(a, capture_output=True, text=True, check=True, cwd=T / "repo").stdout

def clean_log(c):
    """What a person sees in the log view: job and step names, no repository name, no time stamps."""
    out = []
    for l in (T / "logs" / f"{c}.raw.txt").read_text().splitlines():
        parts = l.split("\t", 2); body = re.sub(r"^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ", "", parts[-1])
        out.append(re.sub(r"lendline-lab-\w+", "lendline", re.sub(r"\x1b\[[\d;]*m", "", body)).replace("<owner>", "library"))
    return "\n".join(out) + "\n"

def tree(d):
    h = hashlib.sha256()
    for p in sorted(d.rglob("*")):
        if p.is_file() and ".git" not in p.relative_to(d).parts: h.update(str(p.relative_to(d)).encode() + p.read_bytes())
    return h.hexdigest()

def prepare(c, arm):
    wd = cc_run.new_workdir("s11", None, git_commit=False)                 # the name must not say which case it is
    (wd / "ci.log").write_text(clean_log(c))
    if arm != "log":
        (wd / "change.diff").write_text(f"Title: {CASES[c][0]}\n\n" + sh("git", "diff", f"lab/s11-base-{c}", f"lab/s11-{c}"))
        (wd / "code").mkdir(); tar = subprocess.run(["git", "archive", f"lab/s11-{c}"], capture_output=True, check=True, cwd=T / "repo").stdout
        subprocess.run(["tar", "-x", "-C", str(wd / "code")], input=tar, check=True)
        for f in ("scripts/bot.sh", ".github/workflows/bot.yml", ".github/CODEOWNERS"): (wd / "code" / f).unlink(missing_ok=True)      # lab-only files
    if arm == "rerun":
        s = json.loads((T / "reruns.json").read_text())[c]; more = s["attempts"][s["failed_at"]:s["failed_at"] + 3]
        (wd / "reruns.txt").write_text("".join(f"rerun {i}: {'failed' if x == 'failure' else 'passed'}\n" for i, x in enumerate(more, 1)))
    return wd

def one(book, arm, model, rep, c):
    path = T / book
    if path.exists() and any((r["arm"], r["model"], r["rep"], r["task"]) == (arm, MODELS[model], rep, c) and not r["is_error"] for r in map(json.loads, path.read_text().splitlines())): return
    wd = prepare(c, arm); before = tree(wd)
    try:
        rec = cc_run.run(PROMPT.format(files=FILES[arm]), wd, part="s11", arm=arm, task=c, rep=rep, model=MODELS[model], permission_mode="dontAsk", timeout=600,
                         settings={"sandbox": {"autoAllowBashIfSandboxed": False}}, extra_args=["--tools", "Read,Grep,Glob", "--json-schema", json.dumps(SCHEMA)], note=book)
        out = None
        for line in reversed(Path(rec["transcript"]).read_text().splitlines()):
            e = json.loads(line)
            if e.get("type") == "result": out = e.get("structured_output"); break
        keys = "arm task rep model cc_version session_id is_error subtype num_turns wall_s run_cost_usd input_tokens output_tokens cache_read cache_write n_tool_calls tool_calls permission_denials sandbox_enabled sandbox_warning transcript".split()
        res = {**{k: rec.get(k) for k in keys}, "truth": CASES[c][3], "out": out, "unchanged": tree(wd) == before}
        with open(path, "a") as f: f.write(json.dumps(res, ensure_ascii=False) + "\n")
        print(arm, model, rep, c, CASES[c][3], "->", (out or {}).get("verdict"), f"turns {rec['num_turns']} {rec['wall_s']:.0f}s ${rec['run_cost_usd'] or 0:.3f} sandbox {rec['sandbox_enabled']} denied {rec['permission_denials']} unchanged {res['unchanged']}", "ERR " + str(rec["subtype"]) if rec["is_error"] else "", flush=True)
    finally: shutil.rmtree(wd)

if __name__ == "__main__":
    book, arm, model, rep = sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])
    with ThreadPoolExecutor(2) as ex: list(ex.map(lambda c: one(book, arm, model, rep, c), sys.argv[6:] or list(CASES)))
