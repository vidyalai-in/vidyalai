#!/bin/bash
# train all four modes for one seed (run under the GPU lock)
P=/home/amit/.cache/vidyalai-scratch/frontiers/.venv/bin/python
cd /home/amit/.cache/vidyalai-scratch/n13
for m in $MODES; do timeout 800 $P train.py $m $1 6000 2>&1 | grep -v -i warn; done
