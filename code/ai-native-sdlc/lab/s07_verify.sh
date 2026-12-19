#!/bin/bash
# verify.sh: is this change done? Run it from anywhere in the repository: ./verify.sh [base, default origin/main]
# Exit 0 means every check passed. Edit the next line for your project.
CODE=lendline TESTS=tests RUN="python -m pytest -q --tb=short"

stop() { echo "NOT DONE: $*"; exit 1; }
bad() { echo "NOT DONE: $*"; failed=1; }
failed=0
cd "$(git rev-parse --show-toplevel)" || stop "not in a git repository"
base=$(git merge-base "${1:-origin/main}" HEAD) || stop "no common commit with ${1:-origin/main}"
tmp=$(mktemp -d) && trap 'rm -rf "$tmp"' EXIT || stop "no temporary folder"
# A snapshot of all files, committed or not, made without touching your staging area.
cp "$(git rev-parse --git-path index)" "$tmp/index" && now=$(export GIT_INDEX_FILE="$tmp/index"; git add -A && git write-tree) || stop "git can't read the files"

# 1. The whole suite passes.
$RUN || bad "the test suite doesn't pass"

# 2. Existing tests only gain lines. Changing or deleting one needs its owner.
git diff --numstat --no-renames --diff-filter=MDT "$base" "$now" -- "$TESTS" > "$tmp/tests" || stop "git diff failed"
edited=$(while IFS=$'\t' read -r _ gone path; do [ "$gone" = 0 ] || echo "$path"; done < "$tmp/tests")
if [ -n "$edited" ] && [ -n "$TESTS_APPROVED_BY" ]; then echo "Existing tests changed, approved by $TESTS_APPROVED_BY:" $edited
elif [ -n "$edited" ]; then bad "existing tests were changed or deleted, which needs their owner's approval:" $edited; fi
git diff "$base" "$now" -- "$TESTS" > "$tmp/diff" || stop "git diff failed"
grep -qE '^\+.*\b(skip|skipif|xfail|importorskip)\b' "$tmp/diff" && bad "a test is switched off"

# 3. The tests notice when the change is missing: run them on the old code. A refactor has to pass there instead.
if ! git diff --quiet "$base" "$now" -- "$CODE"; then
  mkdir "$tmp/old" && git archive "$base" | tar -x -C "$tmp/old" && rm -rf "$tmp/old/$TESTS" && cp -r "$TESTS" "$tmp/old/$TESTS" || stop "can't rebuild the old code"
  (cd "$tmp/old" && PYTHONPATH="$tmp/old/$(dirname "$CODE")" $RUN) > "$tmp/log" 2>&1; old=$?
  echo "The same tests on the old code: $(tail -n 1 "$tmp/log")"
  if [ -z "$REFACTOR" ] && [ $old = 0 ]; then bad "the tests also pass without this change, so nothing tests it"; fi
  if [ -n "$REFACTOR" ] && [ $old != 0 ]; then bad "declared a refactor, but its tests fail on the old code"; fi
fi

[ $failed = 0 ] && echo "DONE: $(git rev-parse --short "$now") (all files) against $(git rev-parse --short "$base")"
exit $failed
