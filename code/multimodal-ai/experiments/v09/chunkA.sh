free -m | sed -n 2p
$HOME/.cache/vidyalai-scratch/mm/.venv/bin/python exp1_wer.py small --beams 5 2>&1 | grep -v -i "warn\|deprecat\|Loading weights\|attention mask\|generation_config"
$HOME/.cache/vidyalai-scratch/mm/.venv/bin/python exp2_noise.py tiny 2>&1 | grep -v -i "warn\|deprecat\|Loading weights\|attention mask\|generation_config"
