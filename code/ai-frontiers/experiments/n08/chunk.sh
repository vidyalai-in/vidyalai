#!/bin/bash
# Usage: chunk.sh "K smax seed" ... ; trains each config under one GPU lock hold, logs locked seconds.
cd /home/amit/.cache/vidyalai-scratch/n08
s=$(date +%s)
flock /home/amit/.cache/vidyalai-scratch/gpu.lock systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 timeout 840 env LD_LIBRARY_PATH=/usr/lib/wsl/lib bash -c '
for cfg in "$@"; do set -- $cfg; /home/amit/.cache/vidyalai-scratch/frontiers/.venv/bin/python train.py $1 $2 $3 3000 > log_K$1_s$2_seed$3.txt 2>&1 || echo FAIL $cfg; done; /home/amit/.cache/vidyalai-scratch/frontiers/.venv/bin/python evalm.py ckpt_K16_s0.2_*.pt ckpt_K16_s-0.1_*.pt > eval_log2.txt 2>&1; echo "locked $SECONDS s: $*" >> gpu_log.txt' _ "$@"
echo "chunk [$*] $(( $(date +%s) - s ))s (includes lock wait)" >> gpu_log.txt
