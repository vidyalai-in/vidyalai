"""Do the published bands.py and the simulation's seasonal rule agree, reading by reading? Uses tuning seeds."""
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "s12/template"))
import bands, numpy as np
import s12_bands as B
start, n, bad = datetime(2026, 11, 2, tzinfo=timezone.utc), 0, 0      # a Monday
for m in B.FAULTS:
    x, req = B.series(m, 11, 3, B.multipliers("step", B.FAULTS[m]["step"], np.array([100, 200, 300]), 3))
    f = B.detect((x, req), "seasonal", m)
    for s in range(3):
        for t in range(B.HIST, B.T, 3):
            got = bands.tier(start, list(x[s, :t + 1]), None if req is None else list(req[s, :t + 1]), B.MIN[m])["tier"] != "none"
            n += 1; bad += got != f[s, t - B.HIST]
print("readings compared", n, "disagreements", bad)
