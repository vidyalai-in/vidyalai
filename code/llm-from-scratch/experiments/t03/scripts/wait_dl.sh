until grep -q "download done" $HOME/.cache/vidyalai-scratch/t03/logs/sample_download.log; do sleep 15; done; tail -12 $HOME/.cache/vidyalai-scratch/t03/logs/sample_download.log
