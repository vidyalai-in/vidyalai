#!/bin/bash
# Isolated Ollama 0.40.22 on 127.0.0.1:11435: own HOME and model dir, cloud off, one request at a time.
C=$HOME/.cache/vidyalai-scratch/c15
exec env -i PATH=/usr/bin:/bin HOME=$C/ollama-home OLLAMA_MODELS=$C/ollama-models OLLAMA_HOST=127.0.0.1:11435 \
  OLLAMA_CONTEXT_LENGTH=${CTX:-65536} OLLAMA_KV_CACHE_TYPE=${KV:-q8_0} OLLAMA_FLASH_ATTENTION=1 \
  LLAMA_ARG_CACHE_RAM=${CACHE_RAM:-1024} OLLAMA_KEEP_ALIVE=60m OLLAMA_NO_CLOUD=1 OLLAMA_NUM_PARALLEL=1 \
  XDG_RUNTIME_DIR=/run/user/$(id -u) DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus \
  systemd-run --user --scope -q -p MemoryMax=6G -p MemorySwapMax=0 $C/ollama-bin/bin/ollama serve
