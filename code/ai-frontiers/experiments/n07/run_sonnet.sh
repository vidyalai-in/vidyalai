#!/bin/bash
cd /home/amit/.cache/vidyalai-scratch/n07
PY=/home/amit/.cache/vidyalai-scratch/frontiers/.venv/bin/python
timeout 600 tail --pid=1511014 -f /dev/null
timeout 3000 $PY proofs.py batch sonnet_off prove_forced
echo SONNETDONE
