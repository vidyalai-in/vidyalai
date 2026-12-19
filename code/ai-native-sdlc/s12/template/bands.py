"""Compare the newest hourly reading with the same hour on similar days.

Reads JSON on stdin: {"start": "2026-11-02T00:00:00+00:00", "readings": [...], "requests": [...]}. Readings are hourly,
oldest first, six weeks or more; put null where data is missing or a past incident was cut out. "requests" is only
for a rate (a share from 0 to 1): how many requests each reading is based on. Prints the tier of the newest reading."""
import json
import statistics
import sys
from datetime import datetime, timedelta

WEEKS = 6
ACT, DIAGNOSE, DRIFT = 10, 6, 3     # spreads above normal: one reading, one reading, four readings in a row
FLOOR = 0.05                        # never take the spread as less than 5% of normal


def score(start, readings, i, requests=None, min_spread=1e-9):
    """How many spreads reading i is above the median for its hour, with weekdays and weekends kept apart."""
    weekend = lambda k: (start + timedelta(hours=k)).weekday() >= 5
    past = [readings[k] for k in range(i - 24, max(i - WEEKS * 168, 0) - 1, -24)
            if weekend(k) == weekend(i) and readings[k] is not None]
    if len(past) < 8 or readings[i] is None:
        return 0.0, None            # too little history to judge
    normal = statistics.median(past)
    spread = 1.4826 * statistics.median(abs(r - normal) for r in past)
    chance = 0
    if requests:                    # a rate from few requests jumps about by chance alone
        usual = statistics.mean(r for r in readings[max(i - WEEKS * 168, 0):i] if r is not None)
        chance = (usual / max(requests[i], 1)) ** 0.5
    return (readings[i] - normal) / max(spread, FLOOR * normal, chance, min_spread), normal


def tier(start, readings, requests=None, min_spread=1e-9):
    last = len(readings) - 1
    recent = [score(start, readings, k, requests, min_spread) for k in range(max(last - 3, 0), last + 1)]
    now, normal = recent[-1]
    drift = len(recent) == 4 and min(s for s, _ in recent) > DRIFT
    name = "act" if now > ACT else "diagnose" if now > DIAGNOSE or drift else "none"
    return {"tier": name, "reading": readings[-1], "normal": normal, "score": round(now, 1)}


if __name__ == "__main__":
    data = json.load(sys.stdin)
    print(json.dumps(tier(datetime.fromisoformat(data["start"]), data["readings"], data.get("requests"),
                          data.get("min_spread", 1e-9))))
