#!/bin/bash
cd /home/amit/.cache/vidyalai-scratch/n07
PY=/home/amit/.cache/vidyalai-scratch/frontiers/.venv/bin/python
for a in "haiku_off prove" "haiku_off neutral" "haiku_think prove" "haiku_think neutral" "sonnet_off prove"; do
  timeout 3000 $PY proofs.py batch $a
done
echo ALLDONE
