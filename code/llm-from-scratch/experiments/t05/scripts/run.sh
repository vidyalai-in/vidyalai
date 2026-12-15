#!/bin/bash
# usage: run.sh <logname> <python args...>   (logs nvidia-smi every 1 s alongside; runs from fromscratch/)
export LD_LIBRARY_PATH=/usr/lib/wsl/lib HF_HOME=$HOME/.cache/vidyalai-scratch/hf PYTHONPATH=$HOME/.cache/vidyalai-scratch/fromscratch
D=$HOME/.cache/vidyalai-scratch/t05; name=$1; shift
cd $HOME/.cache/vidyalai-scratch/fromscratch
/usr/lib/wsl/lib/nvidia-smi --query-gpu=timestamp,clocks.sm,clocks.mem,power.draw,enforced.power.limit,temperature.gpu,memory.used --format=csv,noheader -lms 1000 > $D/logs/$name.smi.csv &
SMI=$!
$HOME/.cache/vidyalai-scratch/gpu/.venv/bin/python "$@" 2>&1 | tee $D/logs/$name.out
rc=${PIPESTATUS[0]}
kill $SMI
exit $rc
