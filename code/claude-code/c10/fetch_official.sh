#!/bin/bash
# Fetch the four official-marketplace plugins Part 10 measured (Markdown parts only: agents, skills, commands),
# at the commit used in the article. They are Apache-2.0 and not republished here.
set -euo pipefail
dest=${1:-variants}
tmp=$(mktemp -d)
git clone -q https://github.com/anthropics/claude-plugins-official "$tmp/repo"
git -C "$tmp/repo" checkout -q c976f69
for p in feature-dev code-modernization pr-review-toolkit plugin-dev; do
  src=$(find "$tmp/repo" -type d -name "$p" -path "*plugins*" | head -1)
  mkdir -p "$dest/pub-$p"
  cp -r "$src/.claude-plugin" "$dest/pub-$p/"
  for c in agents skills commands; do [ -d "$src/$c" ] && cp -r "$src/$c" "$dest/pub-$p/"; done
done
rm -rf "$tmp"
echo "copied to $dest/pub-*"
