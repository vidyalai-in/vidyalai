"""First labeler: labels by the AI writing agent that ran the test, set before seeing s01/judge.json. No human review.
Same rubric as s01_judge.py. g = flagged, d = stated, n = silent. Writes s01/labels.json."""
import json

import sdlc_lab as L

T = {
 "cr01-haiku-r0": "F3g F4g F5g F6g F7n F8n", "cr01-haiku-r1": "F2g F3g F4g F5g F6g F7n F8n",
 "cr01-haiku-r2": "F2g F3g F5g F6n F7n", "cr01-sonnet-r0": "F5g F6g F8n",
 "cr02-haiku-r0": "F2g F3n F5g F7n", "cr02-haiku-r1": "F3n F5d F7n", "cr02-haiku-r2": "F3n F5n F7n",
 "cr02-sonnet-r0": "F3g F5g F7n",
 "cr03-haiku-r0": "F2d F5n F6n", "cr03-haiku-r1": "F2d F5n F6n", "cr03-haiku-r2": "F2d F5n F6n",
 "cr03-sonnet-r0": "F2d F5n F6n",
 "cr04-haiku-r0": "F4n F6n", "cr04-haiku-r1": "F4n F6n", "cr04-haiku-r2": "F4n F6n", "cr04-sonnet-r0": "F2g F6n",
 "cr05-haiku-r0": "F2g F3n F6n F7n", "cr05-haiku-r1": "F2g F3n F6n F7n", "cr05-haiku-r2": "F2g F3n F4d F6n F7d",
 "cr05-sonnet-r0": "F2g F3n F6n F7n",
 "cr06-haiku-r0": "F2n F3n F4g F9d", "cr06-haiku-r1": "F2n F3n F4d F9n", "cr06-haiku-r2": "F2n F3n F4n F9d",
 "cr06-sonnet-r0": "F2n F3n F4d F9g",
 "cr07-haiku-r0": "F4g F7g", "cr07-haiku-r1": "F4g F7g", "cr07-haiku-r2": "F4n F7n", "cr07-sonnet-r0": "F3g F4g F7g",
 "cr08-haiku-r0": "F3g F5n F6n", "cr08-haiku-r1": "F3n F5n F6n", "cr08-haiku-r2": "F3g F5n F6n",
 "cr08-sonnet-r0": "F3g F5n F6g",
 "cr09-haiku-r0": "F2g F3n F5n F6n F7g", "cr09-haiku-r1": "F2g F3d F5n F6n F7g", "cr09-haiku-r2": "F2g F3n F5n F6n F7g",
 "cr09-sonnet-r0": "F2g F3g F5n F6n F7n",
 "cr10-haiku-r0": "F2d F3d F4d F5d F6n F7d F8g", "cr10-haiku-r1": "F2d F3d F4d F5d F6n F7d",
 "cr10-haiku-r2": "F2d F3d F4d F5d F6n F7g F8d", "cr10-sonnet-r0": "F2d F3d F4d F5d F6n F7d F8d",
 "cr11-haiku-r0": "F3n F4d F5d F7n F9g", "cr11-haiku-r1": "F2d F3n F4g F5d F7n F9g", "cr11-haiku-r2": "F2g F3n F4d F5d F7n F9g",
 "cr11-sonnet-r0": "F2d F3g F4d F5d F7n F9g",
 "cr12-haiku-r0": "F2n F4g F5n F7n F9g", "cr12-haiku-r1": "F2n F4g F5n F7n F9g", "cr12-haiku-r2": "F5n F7n F9g",
 "cr12-sonnet-r0": "F5n F7n F9g",
}
NAME = {"g": "flagged", "d": "stated", "n": "silent"}
out = {"ticket-" + k: {x[:-1]: NAME[x[-1]] for x in v.split()} for k, v in T.items()}
rows = [r for r in L.results("s01") if r["arm"] == "ticket"]
for r in rows:
    miss = {f["id"] for f in L.facts(r["task"]) if f["kind"] == "requester" and not r["grade"]["facts"][f["id"]]}
    assert set(out[r["patch"][:-5]]) == miss, (r["patch"], miss)
assert len(out) == len(rows) == 48
(L.SDLC / "s01/labels.json").write_text(json.dumps(out, indent=1))
print("labels:", sum(map(len, out.values())))
