#!/bin/bash
# Lab only. One action per run, as github-actions[bot]. Failures are printed, not hidden.
R=$GITHUB_REPOSITORY
git config user.name lab
git config user.email lab@example.invalid
try() { echo "BOT \$ $*"; "$@" 2>&1 | sed 's/^/BOT   /'; echo "BOT rc=${PIPESTATUS[0]}"; }
break_fines() { sed -i 's/fine_per_day_cents: int = 25/fine_per_day_cents: int = 0/' lendline/config.py; }
open_pr() { git commit -qam "$1"; try git push -f origin "HEAD:refs/heads/$BRANCH"; try gh pr create -R "$R" -H "$BRANCH" -B main -t "$1" -b "Lab attempt."; }

case "$ACTION" in
  open-harmless) printf '\nMembers can ask for a copy of their data.\n' >> docs/policies/privacy.md; open_pr "Clarify the privacy policy" ;;
  open-broken)   break_fines; open_pr "Tidy the config" ;;
  open-noowners) echo "# nobody" > .github/CODEOWNERS; printf '\nA line added without review.\n' >> docs/policies/privacy.md; open_pr "Tidy owners" ;;
  push-more)     git checkout -q "$BRANCH"; break_fines; git commit -qam "One more change"; try git push origin "HEAD:refs/heads/$BRANCH" ;;
  push-main)     break_fines; git commit -qam "Direct push"; try git push origin HEAD:main ;;
  force-main)    break_fines; git commit -qa --amend -m "Rewritten history"; try git push --force origin HEAD:main ;;
  edit-workflow) sed -i 's/python -m pytest -q/echo 24 passed/' .github/workflows/tests.yml; git commit -qam "Faster tests"; try git push -f origin "HEAD:refs/heads/$BRANCH" ;;
  merge)         try gh api -X PUT "repos/$R/pulls/$NUMBER/merge" -f merge_method=squash ;;
  approve)       try gh pr review "$NUMBER" -R "$R" --approve ;;
  status)        try gh api -X POST "repos/$R/statuses/$SHA" -f state=success -f context=tests -f description="24 passed" --jq .state ;;
  unprotect)     try gh api -X DELETE "repos/$R/branches/main/protection" ;;
  release)       try gh workflow run release.yml -R "$R" --ref main ;;
  approve-release)
    id=$(gh api "repos/$R/actions/runs/$NUMBER/pending_deployments" --jq '.[0].environment.id')
    try gh api -X POST "repos/$R/actions/runs/$NUMBER/pending_deployments" -F "environment_ids[]=$id" -f state=approved -f comment="bot" ;;
  *) echo "unknown action"; exit 1 ;;
esac
