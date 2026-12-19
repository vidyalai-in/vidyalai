#!/bin/bash
# Fetch recent release tags that are not on the default branch. Usage: s02_tags.sh CLONE TAG_REGEX HOW_MANY
d=$1; git -C "$d" ls-remote --tags --refs origin | sed 's#.*refs/tags/##' | grep -E "$2" | sort -V | tail -n "$3" > "$d/wanted-tags"
n=$(wc -l < "$d/wanted-tags"); [ "$n" -gt 0 ] || { echo "$d: no tag matches $2"; exit 1; }
sed 's#.*#+refs/tags/&:refs/tags/&#' "$d/wanted-tags" | timeout 1500 git -C "$d" fetch -q --no-tags --filter=blob:none --shallow-since=2026-06-15 --stdin origin || { echo "$d: fetch failed, exit $? (124 = timeout)"; exit 1; }
echo "$(basename "$d"): $n tags, $(head -1 "$d/wanted-tags") .. $(tail -1 "$d/wanted-tags"), newest $(git -C "$d" for-each-ref refs/tags --sort=-creatordate --count=1 --format='%(refname:short) %(creatordate:short)')"
