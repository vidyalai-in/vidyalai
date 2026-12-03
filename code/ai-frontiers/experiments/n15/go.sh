#!/bin/bash
# go.sh <seed> <arms> <steps> <lr>: one locked chunk
export LD_LIBRARY_PATH=/usr/lib/wsl/lib HF_HOME=/home/amit/.cache/vidyalai-scratch/hf HF_HUB_OFFLINE=1
cd /home/amit/.cache/vidyalai-scratch/n15
flock /home/amit/.cache/vidyalai-scratch/gpu.lock systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 timeout 1500 /home/amit/.cache/vidyalai-scratch/frontiers/.venv/bin/python run.py "$@" 2>&1 | grep -a '^{\|Error\|error\|Trace' | cut -c1-500
