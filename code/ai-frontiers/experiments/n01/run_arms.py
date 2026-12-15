"""Run CraftWorld arms over seeds; resumable. Usage: run_arms.py <arm> <seed_from> <seed_to> [workers]
arms: solo240, team4_240, team4_480, sonnet_solo240 ..."""
import os
import sys, json, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import craftworld as cw, ledger

ARMS = {"solo240": (1, 240, "claude-haiku-5-5"), "team4_240": (4, 240, "claude-haiku-5-5"),
        "team4_480": (4, 480, "claude-haiku-5-5"), "team3_240": (3, 240, "claude-haiku-5-5"), "team2_240": (2, 240, "claude-haiku-5-5"),
        "sonnet_solo240": (1, 240, "claude-sonnet-5-5")}
arm, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
workers = int(sys.argv[4]) if len(sys.argv) > 4 else 6
size, total, model = ARMS[arm]
out = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n01/runs")); out.mkdir(exist_ok=True)
summ = out / "summaries.jsonl"
done = {json.loads(l)["label"] for l in summ.read_text().splitlines()} if summ.exists() else set()
lock = threading.Lock()
max_cost = 0.40 if "haiku" in model else 2.0

def one(seed):
    label = f"{arm}-s{seed}"
    if label in done:
        return
    try:
        s = cw.run_game(seed, size, model=model, total_actions=total, out_dir=out, label=label, max_cost=max_cost)
    except ledger.BudgetExceeded as e:
        print("BUDGET", label, e, flush=True); return
    s["arm"] = arm
    with lock:
        with summ.open("a") as f:
            f.write(json.dumps(s, default=str) + "\n")
    print(label, s["outcome"], s["actions_used"], s["deaths"], f"${s['cost']:.4f}", flush=True)

with ThreadPoolExecutor(max_workers=workers) as ex:
    list(ex.map(one, range(a, b + 1)))
print(ledger.report())
