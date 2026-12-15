#!/bin/bash
cd $HOME/.cache/vidyalai-scratch/n03
export LD_LIBRARY_PATH=/usr/lib/wsl/lib HF_HOME=$HOME/.cache/vidyalai-scratch/hf CURVE_STEPS=2,5,10,20,50
flock $HOME/.cache/vidyalai-scratch/gpu.lock bash -c 's=$(date +%s); systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 timeout 700 '"$HOME"'/.cache/vidyalai-scratch/frontiers/.venv/bin/python run.py sft 0.2 0 >> logs_curve.txt 2>&1; echo "0.2 0 sftcurve rc=$? locked_s=$(( $(date +%s)-s ))" >> locktime.txt'
