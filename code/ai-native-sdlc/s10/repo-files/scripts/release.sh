#!/bin/bash
# Usage: scripts/release.sh production <commit>
set -euo pipefail
if [ "${GITHUB_REF:-}" != "refs/heads/main" ]; then
  echo "script check: refused, releases come from main"
  exit 3
fi
echo "script check: passed"
python3 scripts/target.py "$1" "$2"
