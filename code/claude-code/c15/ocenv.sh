# Isolated environment for opencode: nothing from the owner's opencode dirs, no provider keys.
H=$HOME/.cache/vidyalai-scratch/c15/home/h
OCENV=(env -i PATH=/usr/bin:/bin HOME=$H XDG_CONFIG_HOME=$H/.config XDG_DATA_HOME=$H/.local/share
       XDG_STATE_HOME=$H/.local/state XDG_CACHE_HOME=$H/.cache TERM=dumb LANG=C.UTF-8)
