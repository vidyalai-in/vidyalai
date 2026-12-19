"""Ask Haiku for a tier, one pull request per run, no tools. Usage: python3 s09_run.py pilot|main|repeat"""
import concurrent.futures as cf, json, pathlib, shutil, sys, threading
sys.path.insert(0, str(pathlib.Path.home() / ".cache/vidyalai-scratch/cc/lab")); import cc_run
R = pathlib.Path(__file__).resolve().parents[1]; S = R / "s09"; LOCK = threading.Lock(); OUT = S.parent / "s09_raw/model.jsonl"
SCHEMA = json.dumps({"type": "object", "properties": {"tier": {"type": "string", "enum": ["low", "medium", "high"]}, "reason": {"type": "string", "description": "at most 25 words"}}, "required": ["tier", "reason"], "additionalProperties": False})
def prompt(k):
    d = json.loads((S.parent / "s09_raw/inputs" / (k.replace("/", "-") + ".json")).read_text()); diff = d["diff"]; cut = len(diff) > 24000
    fl = "\n".join(f"{p} +{a} -{b}" for p, a, b in d["files"][:150]) + ("\n(more files not listed)" if d["n"] > 150 else "")
    return (S / "prompt.md").read_text().format(about=(S / "policies" / f"{k.split('/')[0]}.txt").read_text().strip(), title=d["title"], body=d["body"][:6000] or "(empty)", n=d["n"], add=d["add"], rem=d["rem"], files=fl,
        cut=" (cut at 24,000 characters)" if cut else "", diff=diff[:24000])
def one(k, arm, rep):
    for attempt in (0, 1):
        wd = cc_run.new_workdir("s09"); 
        try: rec = cc_run.run(prompt(k), wd, "s09", arm, task=k.replace("/", "-"), rep=rep + 10 * attempt, extra_args=["--tools", "", "--json-schema", SCHEMA], timeout=300)
        finally: shutil.rmtree(wd)
        so = next((e["structured_output"] for e in map(json.loads, open(rec["transcript"])) if e.get("type") == "result" and e.get("structured_output")), None)
        with LOCK, open(OUT, "a") as f: f.write(json.dumps(dict(k=k, arm=arm, rep=rep, attempt=attempt, out=so, text=rec["result_text"][:300], **{x: rec.get(x) for x in ("is_error", "subtype", "run_cost_usd", "input_tokens", "output_tokens", "cache_read", "cache_write", "wall_s", "num_turns", "n_tool_calls", "sandbox_enabled", "sandbox_warning", "cc_version", "transcript")})) + "\n")
        if so: return so
        if rec["is_error"] and "limit" in (rec["result_text"] or "").lower(): raise SystemExit("limit: " + rec["result_text"][:200])
    return None
if __name__ == "__main__":
    s = json.loads((S / "sample.json").read_text()); mode = sys.argv[1]
    todo = {"pilot": s["others"][:1] + s["others"][40:41], "main": s["order"], "repeat": s["repeat"]}[mode]; rep = dict(pilot=0, main=0, repeat=1)[mode]
    done = {(json.loads(l)["k"], json.loads(l)["rep"]) for l in OUT.read_text().splitlines() if json.loads(l)["arm"] == mode and json.loads(l)["out"]} if OUT.exists() else set()
    with cf.ThreadPoolExecutor(2) as ex:
        for k, so in ex.map(lambda k: (k, one(k, mode, rep)), [k for k in todo if (k, rep) not in done]): print(k, so and so["tier"], flush=True)
