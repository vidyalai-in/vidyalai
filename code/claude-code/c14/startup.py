"""Start-up comparison without model calls: N alternating connect-only probes, Java SDK vs Python SDK.

Both build fixbot's full options (preset prompt + append, run_tests MCP server, PreToolUse hook, canUseTool,
JSON schema, sandbox settings) and point at the same claude binary; connect() spawns the CLI and completes
the initialize handshake; then the client closes. No prompt is sent, so no model request is made.
"""
import os
import json, statistics, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../lab'))
import cc_run, c14_java as c, hard_tasks as ht, c14_fixbot as f  # noqa: E401,E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 10
wd = f.new_wd("toolz-dissoc-factory")
sfile = c.C14 / "probe-settings.json"
sfile.write_text(json.dumps(f.settings()))
env = cc_run.clean_env(ht.dev_env(wd))
cli = c.REAL_CLAUDE
PY = os.path.expanduser("~/.cache/vidyalai-scratch/c13/venv/bin/python")
rows = []
for i in range(N):
    for lang in (("java", "python") if i % 2 == 0 else ("python", "java")):
        cmd = (["java", "-cp", f.JAVA_CP, "lab.StartupProbe", str(wd), str(sfile), cli] if lang == "java"
               else [PY, str(c.C14 / "py_probe.py"), str(wd), str(sfile), cli])
        t0 = time.perf_counter()
        p = subprocess.run(cmd, cwd=wd, env=env, capture_output=True, text=True, timeout=120)
        wall = time.perf_counter() - t0
        line = [l for l in p.stdout.splitlines() if l.startswith("{")]
        r = dict(lang=lang, i=i, process_wall_s=round(wall, 4), rc=p.returncode, **(json.loads(line[-1]) if line else {}))
        if not line:
            r["stderr"] = c.scrub(p.stderr[-1500:])
        rows.append(r)
        print(r, flush=True)
(c.C14 / "startup.json").write_text(json.dumps(rows, indent=1))
for lang in ("java", "python"):
    rs = [r for r in rows if r["lang"] == lang and "connect_s" in r]
    for k in ("process_wall_s", "connect_s", "close_s", "options_s", "import_s", "jvm_start_to_main_s"):
        v = [r[k] for r in rs if k in r]
        if v:
            print(lang, k, "median", round(statistics.median(v), 3), "min", round(min(v), 3), "max", round(max(v), 3))
print("workdir", wd)
