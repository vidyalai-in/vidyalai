#!/bin/bash
# usage: chain2.sh RATE SEED -> cpt, sft, eval_cpt, eval_sft inside ONE locked chunk (< 15 min total)
cd /home/amit/.cache/vidyalai-scratch/n03
export LD_LIBRARY_PATH=/usr/lib/wsl/lib HF_HOME=/home/amit/.cache/vidyalai-scratch/hf
export GC=1 MICRO=16 ACCUM=2 CLEAN_TOKENS=1500000
avail=$(free -m | awk '/Mem:/{print $7}')
if [ "$avail" -lt 4500 ]; then echo "low mem $avail, stop"; exit 1; fi
flock /home/amit/.cache/vidyalai-scratch/gpu.lock bash -c '
s=$(date +%s); PY=/home/amit/.cache/vidyalai-scratch/frontiers/.venv/bin/python
for st in "cpt 380" "sft 220" "eval_cpt 140" "eval_sft 140"; do set -- $st
  systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 timeout $2 $PY run.py $1 '"$1 $2"' >> logs_'"$1"'_'"$2"'.txt 2>&1 || { echo "'"$1 $2"' $1 FAILED locked_s=$(( $(date +%s)-s ))" >> locktime.txt; exit 1; }
done
echo "'"$1 $2"' all rc=0 locked_s=$(( $(date +%s)-s ))" >> locktime.txt'
echo done $1 $2
