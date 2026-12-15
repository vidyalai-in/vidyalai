#!/bin/bash
# Recording wrapper for the Part 14 lab (examples and the wire trace only).
# Tees the SDK -> CLI (stdin) and CLI -> SDK (stdout) frames of one session to $C14_WIRE_DIR,
# and adds the lab's isolation flags when the SDK did not send them. The CLI itself is unmodified.
D=${C14_WIRE_DIR:?}; mkdir -p "$D"; id=$(date +%s%N)
args=("$@")
has() { for a in "${args[@]}"; do [[ "$a" == "$1" || "$a" == "$1="* ]] && return 0; done; return 1; }
if [[ " $* " == *" -v "* || " $* " == *" --version "* ]]; then exec "$REAL_CLAUDE" "$@"; fi
has --setting-sources || args+=("--setting-sources=project")
has --strict-mcp-config || args+=("--strict-mcp-config")
has --no-session-persistence || args+=("--no-session-persistence")
has --settings || args+=("--settings" "$C14_SANDBOX_SETTINGS")
printf '%s\n' "${args[@]}" > "$D/$id.argv"
date +%s.%N > "$D/$id.t0"
tee "$D/$id.in" | "$REAL_CLAUDE" "${args[@]}" | tee "$D/$id.out"
rc=${PIPESTATUS[1]}
date +%s.%N > "$D/$id.t1"
exit $rc
