import os
import sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lab"))
import c02_workflow as w, cc_run
w.RESULTS = w.OUT / 'pilot.jsonl'
T = {t['id']: t for t in cc_run.load_tasks()}
kind, tid, arm = sys.argv[1], sys.argv[2], sys.argv[3]
row = w.run_plan(T[tid], mode=arm) if kind == 'plan' else w.run_simple(T[tid], arm)
for r in row['runs']:
    print({k: r.get(k) for k in ['arm','sandbox_enabled','sandbox_warning','permission_mode','session_id','is_error','subtype','num_turns','total_cost_usd','permission_denials','wall_s','transcript']})
    print('TOOLS', r['tool_calls']); print('RESULT:', r['result_text'][:800])
print('PLAN:', (row.get('plan') or '')[:800]); print('PLANDIFF', row.get('plan_diff','')[:300]); print('GRADE', row['grade']); print(row['diff_pre'][:600])
