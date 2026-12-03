#!/bin/bash
# full run: seeds 1-3, every arm, in locked chunks
cd /home/amit/.cache/vidyalai-scratch/n15
for s in 1 2 3; do for a in base,same,expand same_dream,expand_dream sleep sleep_old joint; do ./go.sh $s $a 300 2e-3; done; done
