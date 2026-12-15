#!/bin/bash
# usage: gpu.sh <label> <python args...>   -- runs under the shared GPU lock, logs locked minutes
cd $HOME/.cache/vidyalai-scratch/v05
label=$1; shift
flock $HOME/.cache/vidyalai-scratch/gpu.lock bash -c '
t0=$(date +%s); echo "start $(date +%T) '"$label"'"
systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 -E LD_LIBRARY_PATH=/usr/lib/wsl/lib -E HF_HOME='"$HOME"'/.cache/vidyalai-scratch/hf '"$HOME"'/.cache/vidyalai-scratch/mm/.venv/bin/python "$@"
rc=$?; t1=$(date +%s); echo "'"$label"' $t0 $t1 $(( (t1-t0) )) rc=$rc" >> gpu_minutes.log; echo "end $(date +%T) rc=$rc"' _ "$@"
