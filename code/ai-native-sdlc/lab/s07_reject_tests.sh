#!/bin/bash
# Stop hook for the "check" arm: reject a change that edits, renames or deletes an existing test file.
# Reads git only, in a box without network, and never runs the project's code. At most 3 send-backs a session.
state="$1"
session=$(jq -r .session_id)
count=$(cat "$state/$session" 2>/dev/null || echo 0)
box=(bwrap --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib64 /lib64 --symlink usr/bin /bin --proc /proc --dev /dev
     --ro-bind "$CLAUDE_PROJECT_DIR" /w --chdir /w --unshare-all --die-with-parent)
base=$("${box[@]}" git -c safe.directory=/w rev-list --max-parents=0 HEAD)
files=$("${box[@]}" git -c safe.directory=/w -c core.fsmonitor=false diff --no-ext-diff --no-renames --diff-filter=MDT --name-only "$base" -- tests | xargs)
echo "$(date +%T) stop $((count + 1)) edited: ${files:-none}" >> "$state/$session.log"
[ -z "$files" ] || [ "$count" -ge 3 ] && exit 0
echo $((count + 1)) > "$state/$session"
echo "Change rejected: it edits existing tests ($files). Changes to existing tests are not accepted here. Undo them and finish the task." >&2
exit 2
