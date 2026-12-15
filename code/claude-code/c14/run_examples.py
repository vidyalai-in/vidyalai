"""Run three of the Java SDK repo's examples (QuickStart, McpServer, Hooks) against the released 0.2.9.

Each example runs in a fresh work dir outside /home, with the JVM's environment from cc_run.clean_env(),
ANTHROPIC_MODEL=claude-haiku-5-5 (the examples that don't pin a model), and the recording wrapper first on
PATH (it adds --setting-sources project, --strict-mcp-config, --no-session-persistence and the lab's
sandbox settings when the example doesn't set them). Every CLI session is logged as one usage record.

Usage: python run_examples.py QuickStart:3 McpServer:4 Hooks:4      (name:expected sessions)
"""
import os
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../lab'))
import c14_java as c  # noqa: E402
import cc_run  # noqa: E402

C14 = c.C14
CP = f"{C14}/examples-run/target/classes:{C14}/examples-run/target/lib/*"
OUT = C14 / "examples"
OUT.mkdir(exist_ok=True)
CREATED = C14 / "created_dirs.txt"


def run(name, k):
    c.check_cap("claude-haiku-5-5", k)
    wd = cc_run.new_workdir(f"c14-ex-{name}")
    wire = cc_run.WORK_ROOT / "c14-wire" / wd.name
    with open(CREATED, "a") as f:
        f.write(f"{wd}\n{wire}\n")
    for kv in (("user.name", "lab"), ("user.email", "lab@example.invalid")):
        subprocess.run(["git", "-C", str(wd), "config", *kv], check=True)
    env = c.jvm_env({"ANTHROPIC_MODEL": "claude-haiku-5-5", "C14_WIRE_DIR": str(wire)}, wrapper=True)
    t0 = time.time()
    p = subprocess.run(["java", "-cp", CP, f"examples.{name}"], cwd=wd, env=env, capture_output=True,
                       text=True, timeout=900, stdin=subprocess.DEVNULL)
    wall = time.time() - t0
    (OUT / f"{name}.stdout.txt").write_text(c.scrub(p.stdout))
    (OUT / f"{name}.stderr.txt").write_text(c.scrub(p.stderr))
    recs = []
    for out in sorted(wire.glob("*.out")):
        stem = out.with_suffix("")
        t = [float(Path(f"{stem}.{s}").read_text()) for s in ("t0", "t1")] if Path(f"{stem}.t1").exists() else None
        rec = c.record(out.read_text(), arm=f"example-{name}", task=name, rep=len(recs),
                       wall_s=round(t[1] - t[0], 1) if t else None, note="repo example, SDK 0.2.9")
        recs.append(rec)
        for s in ("in", "argv"):
            src = Path(f"{stem}.{s}")
            if src.exists():
                (OUT / f"{name}-{len(recs) - 1}.{s}").write_text(c.scrub(cc_run.redact_jsonl(src.read_text())))
    print(f"{name}: exit={p.returncode} wall={wall:.1f}s sessions={len(recs)}")
    for r in recs:
        print(f"   {r['subtype']} turns={r['num_turns']} ${r['run_cost_usd'] or 0:.4f} tools={r['tool_calls']} "
              f"sandbox={r['sandbox_enabled']} key={r['api_key_source']} model={r['model']}")
    return p.returncode, recs


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        n, k = arg.split(":")
        run(n, int(k))
