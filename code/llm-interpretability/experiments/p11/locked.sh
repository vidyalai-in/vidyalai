#!/bin/bash
# usage: locked.sh <logfile> <timeout_s> <memcap> <python args...>
# Waits for the shared GPU lock, then runs the job with a time limit inside the lock.
# Appends LOCK_ACQUIRED / EXIT lines with epoch seconds, used to total GPU minutes.
log=$1; to=$2; mem=$3; shift 3
export LD_LIBRARY_PATH=/usr/lib/wsl/lib HF_HOME=$HOME/.cache/vidyalai-scratch/hf HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 PYTHONUNBUFFERED=1 PYTHONPATH=$HOME/.cache/vidyalai-scratch/interp
cd $HOME/.cache/vidyalai-scratch/p11
flock $HOME/.cache/vidyalai-scratch/gpu.lock bash -c "echo LOCK_ACQUIRED \$(date +%s) \$(date +%T) >> $log; timeout $to systemd-run --user --scope -q -p MemoryMax=$mem -p MemorySwapMax=0 $HOME/.cache/vidyalai-scratch/interp/.venv/bin/python $* >> $log 2>&1; echo EXIT \$? \$(date +%s) \$(date +%T) >> $log"
