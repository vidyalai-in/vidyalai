#!/bin/bash
# Runs the 30-item x 3-rep quick check for each local config in <=13-minute locked chunks, resuming.
export LD_LIBRARY_PATH=/usr/lib/wsl/lib HF_HOME=/home/amit/.cache/vidyalai-scratch/hf HF_HUB_OFFLINE=1
P=/home/amit/.cache/vidyalai-scratch/frontiers/.venv/bin/python
cd /home/amit/.cache/vidyalai-scratch/n02
for cfg in "Qwen/Qwen3.5-2B bf16" "Qwen/Qwen3.5-0.8B bf16" "Qwen/Qwen3.5-2B nf4"; do
  set -- $cfg; tag=$(basename $1)_$2
  for chunk in 1 2 3 4 5; do
    n=$( [ -f runs/${tag}_eval.jsonl ] && wc -l < runs/${tag}_eval.jsonl || echo 0 )
    [ "$n" -ge 90 ] && break
    avail=$(free -m | awk '/Mem:/{print $7}')
    while [ "$avail" -lt 4500 ]; do sleep 30; avail=$(free -m | awk '/Mem:/{print $7}'); done
    s=$(date +%s)
    flock /home/amit/.cache/vidyalai-scratch/gpu.lock systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 \
      timeout 840 $P run_local.py $1 $2 eval --budget-s 760 2>&1 | grep -v -i "warn\|falling back" | tail -3
    echo "locked_s $(( $(date +%s)-s )) $tag eval chunk $chunk" >> gpu_time.log
  done
done
echo ALL DONE
