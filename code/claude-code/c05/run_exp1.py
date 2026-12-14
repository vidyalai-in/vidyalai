import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lab"))
import c05_permissions as C
d = C.done()
jobs = []
for rep in (0, 1):
    for tid in C.TASKS10:
        for arm in C.ARMS:
            if arm == "default" and rep > 0:
                continue
            if (1, tid, arm, rep, "claude-haiku-5-5") not in d:
                jobs.append((C.run_exp1, (tid, arm, rep)))
print(len(jobs), "runs to do", flush=True)
C.batch(jobs, workers=2)
print("DONE", flush=True)
