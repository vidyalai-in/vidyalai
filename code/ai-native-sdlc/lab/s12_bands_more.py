"""Two extra numbers for demo 1, on the evaluation seeds: how often the course script's diagnose tier would start a run
on these four metrics, and at which hours the plain 3 sigma rule raises its false alarms on the error rate."""
import json
import numpy as np
import s12_bands as B
S, res = 1000, {}
for m in B.FAULTS:
    f = B.detect(B.series(m, 2026, S), "course2", m)
    res[m] = {"course_2s_hours": B.boot(f.sum(1)), "course_2s_alerts": B.boot(B.alerts(f))}
x, n = B.series("error_rate", 2026, S)
f = B.detect((x, n), "sigma", "error_rate")
hour = np.tile(np.arange(B.EVAL) % 24, (S, 1))
night = (hour < 7) | (hour >= 23)
res["error_rate_3s_at_night"] = float((f & night).sum() / f.sum())
res["error_rate_3s_requests_median"] = float(np.median(n[:, B.HIST:][f]))
res["error_rate_3s_errors_median"] = float(np.median((x * n)[:, B.HIST:][f]))
res["requests_median"] = float(np.median(n))
res["night_share_of_hours"] = 8 / 24
(B.OUT / "bands-more.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
