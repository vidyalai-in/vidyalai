#!/bin/sh
# Part 4 main run: two repeats of each arm on cr01-cr12, one after the other.
cd "$(dirname "$0")/../lab"
for rep in 0 1; do for arm in checklist interview; do "$PY" s04_interview.py $arm $rep || exit 1; done; done
for rep in 0 1; do "$PY" s04_interview.py oneshot $rep || exit 1; done
