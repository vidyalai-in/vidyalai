import os
import sys, json; sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import craftworld as cw
mode, seed, total = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
size = 1 if mode == "solo" else int(mode[4:])
s = cw.run_game(seed, size, total_actions=total, out_dir=os.path.expanduser("~/.cache/vidyalai-scratch/n01/pilot"),
                label=f"pilot-{mode}-s{seed}-a{total}")
print(json.dumps({k: s[k] for k in ("outcome","rounds","actions_used","deaths","inventory_errors","looks","loops","calls","cutoffs","usage","cost","wall_s","messages")}, default=str))
