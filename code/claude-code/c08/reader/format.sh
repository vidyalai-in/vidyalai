#!/bin/bash
# PostToolUse hook (matcher Edit|Write): format the Python file Claude just changed.
f=$(jq -r '.tool_input.file_path // ""')
if [[ "$f" == *.py && -f "$f" ]]; then
  ruff format --quiet "$f"
fi
exit 0
