#!/bin/bash
# Stop hook: keep Claude working while changed Python files are unformatted
# or the named tests fail. Gives up after 3 send-backs in one session.
TESTS="tests/test_calc.py"            # name the files; never the whole suite
input=$(cat)
session=$(jq -r '.session_id' <<<"$input")
count_file="${TMPDIR:-/tmp}/claude-stop-$session"
count=$(cat "$count_file" 2>/dev/null || echo 0)
[ "$count" -ge 3 ] && exit 0

cd "$CLAUDE_PROJECT_DIR" || exit 0
files=$( (git diff --name-only HEAD; git ls-files --others --exclude-standard) |
  grep '\.py$' | sort -u | while read -r f; do [ -f "$f" ] && echo "$f"; done)
problems=""
if [ -n "$files" ] && ! out=$(ruff format --check --output-format concise $files 2>&1); then
  problems+="Not formatted, run ruff format on: $(grep unformatted <<<"$out" | cut -d: -f1 | xargs)"$'\n'
fi
if ! out=$(python -m pytest -q -p no:cacheprovider $TESTS 2>&1); then
  problems+="Tests failed: $(tail -1 <<<"$out")"$'\n'"$(grep -E '^(FAILED|ERROR)' <<<"$out" | head -20)"$'\n'
fi
[ -z "$problems" ] && exit 0
echo $((count + 1)) > "$count_file"
printf 'Checks failed. Fix these before you finish:\n%s' "$problems" >&2
exit 2
