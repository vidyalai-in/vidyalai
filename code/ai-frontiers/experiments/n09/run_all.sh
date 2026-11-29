#!/bin/bash
# usage: run_all.sh <worker_index 0|1>
cd /home/amit/.cache/vidyalai-scratch/n09
PY=/home/amit/.cache/vidyalai-scratch/frontiers/.venv/bin/python
i=0
for arm in haiku sonnet haiku_think; do
  reps="0 1 2"; [ "$arm" = sonnet ] && reps="0"
  for rep in $reps; do
    for inst in rows_s0 rows_s1 rows_s2 lowrank_s0 lowrank_s1 lowrank_s2; do
      if [ $((i % 2)) -eq "$1" ]; then
        timeout 1800 $PY harness.py $inst $arm $rep >> logs/run_all_$1.log 2>&1
      fi
      i=$((i+1))
    done
  done
done
echo DONE >> logs/run_all_$1.log
