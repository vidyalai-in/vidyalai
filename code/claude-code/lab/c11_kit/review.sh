#!/bin/bash
# review.sh: headless review of this branch against main. Prints findings as JSON.
# Exit 0: no high-severity finding. Exit 1: at least one. Exit 2: the review failed.
set -uo pipefail
schema='{"type":"object","properties":{"findings":{"type":"array","items":{"type":"object",
"properties":{"file":{"type":"string"},"line":{"type":"integer"},"severity":{"type":"string",
"enum":["high","medium","low"]},"description":{"type":"string"}},
"required":["file","line","severity","description"]}}},"required":["findings"]}'
prompt="Review the pull request whose diff is below. Report only correctness bugs it
introduces, with file, line in the new file, severity and a short description. Read the
surrounding code where you need it. Do not modify files.

<diff>
$(git diff main...HEAD)
</diff>"
out=$(claude -p "$prompt" --model claude-haiku-5-5 --tools "Read,Grep,Glob" \
  --permission-mode dontAsk --max-turns 20 --max-budget-usd 0.25 \
  --output-format json --json-schema "$schema") || { echo "claude exited $?" >&2; exit 2; }
if ! jq -e '.is_error == false and .structured_output != null' >/dev/null <<<"$out"; then
  echo "no findings returned: $(jq -r '.subtype + ": " + (.result // "")' <<<"$out")" >&2; exit 2
fi
jq '.structured_output.findings' <<<"$out"
jq -e '[.structured_output.findings[] | select(.severity == "high")] | length == 0' >/dev/null <<<"$out"
