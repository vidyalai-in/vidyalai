#!/bin/bash
# Commit history only (no file contents), from mid-June 2026 on, for tags and reverts.
r=$1; d=$2/${r#*/}.git; [ -d "$d" ] && exit 0
git clone -q --bare --single-branch --filter=blob:none --shallow-since=2026-06-15 "https://github.com/$r.git" "$d" && echo "cloned $r $(du -sh "$d" | cut -f1)"
