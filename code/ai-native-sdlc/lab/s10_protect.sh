#!/bin/bash
# protect.sh: put the release rules on a GitHub repository, then read them back.
# Usage: ./protect.sh OWNER/REPO CHECK_NAME RELEASE_OWNER_LOGIN
# A person with admin rights runs this. The agent's own login must not be able to.
set -euo pipefail
repo=$1 check=$2 owner_id=$(gh api "users/$3" --jq .id)

# main: one approval from a code owner, on the latest commit; the named check, from
# GitHub Actions only (app 15368); no exception for admins.
gh api -X PUT "repos/$repo/branches/main/protection" --input - >/dev/null <<JSON
{ "enforce_admins": true,
  "required_status_checks": { "strict": false, "checks": [{ "context": "$check", "app_id": 15368 }] },
  "required_pull_request_reviews": {
    "required_approving_review_count": 1, "require_code_owner_reviews": true,
    "dismiss_stale_reviews": true, "require_last_push_approval": true },
  "restrictions": null }
JSON

# production: only runs from main, approved by the release owner, never by whoever started the run.
# can_admins_bypass isn't in GitHub's API reference (December 2026), so check it in the read-back.
gh api -X PUT "repos/$repo/environments/production" --input - >/dev/null <<JSON
{ "prevent_self_review": true, "can_admins_bypass": false,
  "reviewers": [{ "type": "User", "id": $owner_id }],
  "deployment_branch_policy": { "protected_branches": false, "custom_branch_policies": true } }
JSON
gh api -X POST "repos/$repo/environments/production/deployment-branch-policies" -f name=main >/dev/null

# Workflows: read-only by default, and unable to open or approve pull requests.
gh api -X PUT "repos/$repo/actions/permissions/workflow" \
  -f default_workflow_permissions=read -F can_approve_pull_request_reviews=false

# Read back what GitHub stored. Keep this output with the date: it is your evidence.
gh api "repos/$repo/branches/main/protection" --jq '{admins_included: .enforce_admins.enabled,
  checks: .required_status_checks.checks, reviews: .required_pull_request_reviews | del(.url)}'
gh api "repos/$repo/environments/production" --jq '{can_admins_bypass, rules: [.protection_rules[] |
  {type, prevent_self_review}]}'
gh api "repos/$repo/actions/permissions/workflow"
