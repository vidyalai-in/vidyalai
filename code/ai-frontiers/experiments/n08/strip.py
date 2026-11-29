"""Pick one test episode (of the 4 saved per run) and write strip.json for diagrams/n08-strip.py.
Usage: strip.py <episode 0-3> <seed>"""
import sys, json, numpy as np
ep, seed = int(sys.argv[1]), int(sys.argv[2])
STEPS = [0, 6, 16, 24, 32, 48, 64]
truth = np.load("data_test.npz")["frames"][ep]
rows = [{"label": "True frames", "frames": {str(s): truth[s].tolist() for s in STEPS}}]
for arm, lab in [("K4_s0", "4 frames of|context"), ("K16_s0", "16 frames of|context")]:
    ro = np.load(f"eval_{arm}_seed{seed}.npz")["example_ro"][ep]
    rows.append({"label": lab, "frames": {str(s): ro[s].astype(int).tolist() for s in STEPS}})
    print(arm, [int((ro[s] != truth[s]).sum()) for s in STEPS])
json.dump({"episode": ep, "seed": seed, "steps": STEPS, "rows": rows}, open("strip.json", "w"))
