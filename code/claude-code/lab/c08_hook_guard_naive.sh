#!/bin/bash
# Part 8 lab: the naive version of the guard, substring patterns on the raw command (the docs'
# block-rm example, extended to the other two patterns). Compared offline with c08_hook_guard.py.
cmd=$(jq -r '.tool_input.command // ""')
deny() {
  jq -n --arg r "$1" '{hookSpecificOutput: {hookEventName: "PreToolUse",
    permissionDecision: "deny", permissionDecisionReason: $r}}'
  exit 0
}
echo "$cmd" | grep -q 'rm -rf' && deny "rm -rf is blocked"
echo "$cmd" | grep -Eq 'git push.*(--force|-f( |$))' && deny "force push is blocked"
if echo "$cmd" | grep -Eq '(curl|wget) .*https?://'; then
  echo "$cmd" | grep -Eq 'https?://(localhost|127\.0\.0\.1|pypi\.org)' || deny "unknown host"
fi
exit 0
