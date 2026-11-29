#!/bin/bash
cd /home/amit/.cache/vidyalai-scratch/n09
PY=/home/amit/.cache/vidyalai-scratch/frontiers/.venv/bin/python
for rep in 2 1 0; do for inst in lowrank_s2 lowrank_s1 lowrank_s0 rows_s2 rows_s1 rows_s0; do
  timeout 1800 $PY harness.py $inst haiku_think $rep >> logs/run_extra.log 2>&1
done; done
echo DONE >> logs/run_extra.log
