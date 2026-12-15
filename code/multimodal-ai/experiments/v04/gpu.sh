#!/bin/bash
# usage: gpu.sh <label> <python args...>
export LD_LIBRARY_PATH=/usr/lib/wsl/lib HF_HOME=$HOME/.cache/vidyalai-scratch/hf HF_HUB_OFFLINE=1
cd $HOME/.cache/vidyalai-scratch/v04
flock $HOME/.cache/vidyalai-scratch/gpu.lock ./gpu_inner.sh "$@"
