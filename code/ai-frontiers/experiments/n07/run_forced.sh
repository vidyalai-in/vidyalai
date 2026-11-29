#!/bin/bash
cd /home/amit/.cache/vidyalai-scratch/n07
PY=/home/amit/.cache/vidyalai-scratch/frontiers/.venv/bin/python
for a in "haiku_off prove_forced" "haiku_think prove_forced"; do
  timeout 3000 $PY proofs.py batch $a
done
echo FORCEDDONE
