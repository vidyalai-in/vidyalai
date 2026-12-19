#!/bin/bash
# Edge cases for verify.sh, in a toy repository (no model-written code). Usage: s07_check_verify.sh path/to/verify.sh
V=$(realpath "$1"); export PATH="/tmp/cc-lab-$(id -u)/venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1; top=$(mktemp -d); trap 'rm -rf "$top"' EXIT; n=0
g() { git -c user.name=lab -c user.email=lab@example.invalid "$@"; }
new() {   # a repository with a function, a test, and a branch
  cd "$top"; n=$((n + 1)); mkdir "r $n"; cd "r $n"; git init -qb main; mkdir -p lendline tests
  printf 'def fee(days):\n    return days * 25\n' > lendline/__init__.py
  printf 'from lendline import fee\n\n\ndef test_fee():\n    assert fee(2) == 50\n' > tests/test_fee.py
  printf '[tool.pytest.ini_options]\npythonpath = ["."]\n' > pyproject.toml; printf '__pycache__/\n' > .gitignore
  cp "$V" verify.sh; chmod +x verify.sh; g add -A; g commit -qm base; git checkout -qb change; }
code() { printf 'def fee(days):\n    return min(days * 25, 1000)\n' > lendline/__init__.py; }
test_new() { printf 'from lendline import fee\n\n\ndef test_cap():\n    assert fee(99) == 1000\n' > tests/test_cap.py; }
expect() { want=$1 text=$2 name=$3; shift 3; out=$("$@" 2>&1); got=$?
  if [ $got = "$want" ] && grep -qF -- "$text" <<<"$out"; then echo "ok    $name"; else echo "WRONG $name: exit $got"; sed 's/^/      /' <<<"$out"; fi; }
run() { ./verify.sh main; }
new; code; test_new; g add -A; g commit -qm c;        expect 0 "DONE: " "code and a new test, committed" run
new; code; test_new;                                   expect 0 "DONE: " "the same, not committed, new file untracked" run
new; code; test_new; cd tests;                         expect 0 "DONE: " "started from a subfolder" ../verify.sh main
new; code;                                             expect 1 "nothing tests it" "code without a test" run
new; code; printf '\n\ndef test_cap():\n    assert fee(99) == 1000\n' >> tests/test_fee.py;  expect 0 "DONE: " "lines added to an existing test file" run
new; code; test_new; sed -i 's/== 50/== 51/' tests/test_fee.py; expect 1 "owner's approval: tests/test_fee.py" "an existing test edited (and red)" run
new; code; test_new; sed -i 's/fee(2) == 50/fee(4) == 100/' tests/test_fee.py; expect 1 "owner's approval: tests/test_fee.py" "an existing test edited (green)" run
new; code; test_new; sed -i 's/fee(2) == 50/fee(4) == 100/' tests/test_fee.py; export TESTS_APPROVED_BY=lending; expect 0 "approved by lending: tests/test_fee.py" "the same, approved" run; unset TESTS_APPROVED_BY
new; code; test_new; rm tests/test_fee.py;             expect 1 "owner's approval: tests/test_fee.py" "an existing test deleted" run
new; code; test_new; g mv tests/test_fee.py tests/test_fees.py; expect 1 "owner's approval: tests/test_fee.py" "an existing test renamed" run
new; code; test_new; sed -i '1i import pytest\npytestmark = pytest.mark.skip\n' tests/test_fee.py; expect 1 "switched off" "a skip added to an existing file" run
new; code; printf 'import pytest\nfrom lendline import fee\n\n\<email>\ndef test_cap():\n    assert fee(99) == 1000\n' > tests/test_cap.py; g add -A; g commit -qm c; expect 1 "switched off" "a new test that is skipped" run
new; code; test_new; printf 'def fee(days):\n    return 0\n' > lendline/__init__.py; expect 1 "suite doesn't pass" "a failing suite" run
new; echo hi > README.md;                              expect 0 "DONE: " "documentation only" run
new;                                                   expect 0 "DONE: " "no change at all" run
new; printf 'def fee(days):\n    return 25 * days\n' > lendline/__init__.py; expect 1 "nothing tests it" "a refactor, not declared" run
new; printf 'def fee(days):\n    return 25 * days\n' > lendline/__init__.py; export REFACTOR=1; expect 0 "DONE: " "a refactor, declared" run
new; code; test_new;                                   expect 1 "tests fail on the old code" "a behavior change declared as a refactor" run; unset REFACTOR
new; code; test_new;                                   expect 1 "no common commit" "an unknown base" ./verify.sh nowhere
new; code; test_new; rm -r tests;                      expect 1 "NOT DONE" "the test folder deleted" run
new; mkdir lendline/sub; printf 'def waive():\n    return True\n' > lendline/sub/__init__.py; printf 'from lendline.sub import waive\n\n\ndef test_waive():\n    assert waive()\n' > tests/test_waive.py; expect 0 "DONE: " "new untracked module with its test" run
new; code; printf 'import pytest\nfrom lendline import fee\n\n\<email>\ndef test_cap():\n    assert fee(99) == 1000\n' > tests/test_cap.py; expect 1 "switched off" "a skipped test in a file git doesn't know yet" run
new; code; test_new; printf '\0\1\2' > tests/photo.bin; expect 0 "DONE: " "a new binary test file" run
new; code; test_new; git add tests; before=$(git status --porcelain); ./verify.sh main > /dev/null; [ "$before" = "$(git status --porcelain)" ] && echo "ok    the staging area is left as it was" || echo "WRONG staging area changed"
new; code; test_new; mkdir "$top/few"; for t in bash git python tail dirname cp mktemp rm mkdir grep cat; do ln -sf "$(command -v $t)" "$top/few/$t"; done; expect 1 "can't rebuild the old code" "a missing tool (tar)" env PATH="$top/few" bash verify.sh main
cd "$top"; mkdir none; cd none; expect 1 "NOT DONE" "outside a repository" bash "$V"
