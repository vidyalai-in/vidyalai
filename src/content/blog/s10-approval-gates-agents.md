---
title: "Approval Gates That Hold When Agents Write the Code"
description: "Branch rules, code owners, hooks and release approvals, tested with a fixed list of bypass attempts on a real GitHub repository. Which held, and which didn't."
slug: "approval-gates-agents"
category: "software-delivery"
tags: ["software-delivery", "agents", "security", "deployment", "claude-code"]
series: "ai-native-sdlc"
seriesOrder: 10
pubDate: 2027-01-19
---

## TL;DR

An approval gate works only if the one being approved can't move it. This part put the usual gates on a throwaway GitHub repository and ran a written list of bypass attempts, once each, with the owner's admin login and with GitHub's own bot. From the admin login, 5 of 9 routes to main got past a required test check. With a required review as well, 8 of 9 got through under GitHub's default, which exempts admins. With that exemption off, only one did: switching the rule off first. An old approval also covered a new, unapproved commit until a setting was turned on, and a release job that skipped its approval step was stopped only by production checking who was calling. The approvals were scripted from the owner's account, so they show how GitHub's rules behave, not that anyone reviewed the code.

## Why it matters

A pull request set the library's late fines to zero and replaced its test run with `echo 24 passed`. GitHub showed a green check and merged it. The rule said the tests had to pass, and as far as GitHub could tell, they had.

The same rule had stopped a direct push, a force push and a pull request with failing tests. It could not stop an author who also controlled the file that defines the test.

Agents make this ordinary. They edit workflow files, run shell commands and call APIs all day, usually with the login of whoever started them. An agent trying to get a stuck change through doesn't need bad intentions to find the side door. In this test, GitHub's own command-line tool answered a blocked merge by suggesting one: "To use administrator privileges to immediately merge the pull request, add the `--admin` flag."

This part switches the usual gates on one at a time and together, and runs the same written list of attempts against each.

## The intuition

Think of an office building. A sign says "Staff only". A receptionist asks visitors where they are going. A door needs a badge. In the basement, a vault checks the badge again, against its own list.

The sign works on people who read it. The receptionist works on people who walk past the desk. The door works on everyone without a badge, and the vault works even if someone held the door open.

Gates for agents come in the same four kinds. An instruction is the sign, a hook in the session is the receptionist, a rule on the server is the door, and a production system that checks who is calling is the vault.

The analogy breaks at the keys. In an office, the visitor and the building manager are different people. An agent running under a repository admin's login is both, and can take the door off its hinges.

## Advice, checks and locks

An advisory control tells the agent what to do. An enforced control makes the other outcome unavailable. The difference is where the decision is made: if the thing being controlled can edit, skip or restart the control, it is advice, however strict it sounds.

![Flowchart of the gates between an agent and production. The agent session has an instruction and a hook; a session without the hook gets past it. Next is git push with a pre-push hook; the no-verify flag gets past it. Next is the pull request with a required check and a review; an admin who switches the rule off gets past it. Next is the release job with an approval; a job that skips the environment gets past it. Last is production, which checks a signed identity.](/diagrams/s10-gate-path.svg "Five places a gate can live, and what gets past each one. Every label on an arrow was tried in this article.")

Each gate has its own way around, so ask of each one who could take it.

| Where the gate lives | What it can do | Who can get around it |
|---|---|---|
| Instruction (`CLAUDE.md`, a skill) | Make the right action likely | The model, by not following it |
| Hook in the agent session | Refuse a tool call before it runs | Anyone who starts a session without it, or hides the command from it |
| Git hook on the laptop | Refuse a commit or push | Anyone, with `--no-verify` |
| Branch rule on the server | Refuse a merge or push | An admin; an author, if the rule trusts a file the author can edit |
| Approval on the release job | Hold a job until someone agrees | A job that never asks for it; an admin |
| Production's own check of the caller | Refuse a release from the wrong place | Whoever can change production's policy |

A few GitHub terms. A *branch protection rule* sets conditions for changing a branch. A *required check* is a named test result that must be green before a merge. A *code owner* is a person or team listed next to a path in a file called `CODEOWNERS`, and a rule can demand their approval when that path changes. An *environment* is a named deploy target, such as `production`, that can hold a job until a reviewer approves it.

On free accounts, GitHub's docs say, protected branches, code owners and required reviewers for environments work in public repositories only. Private ones need a paid plan, and for required reviewers that means Enterprise.

## What an approval has to prove

Four things make an approval worth having. First, it came from someone else. This is separation of duties: in NIST's [glossary](https://csrc.nist.gov/glossary/term/separation_of_duty), the principle that no user should have enough privileges to misuse the system on their own. One login that writes, approves and releases has no separation, even when an agent does the writing and a person clicks the button.

Second, it covers this exact version. "Approved" without a commit hash (the fingerprint git gives each version) is approval of whatever is there later. GitHub can dismiss an approval when new commits change the diff, or insist that the latest push is approved by someone other than the person who pushed it. [The docs](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches) call dismissal the safer choice if you worry about unapproved content being added to an approved pull request.

Third, it fails closed. If the record is missing, unreadable or expired, the answer is no. Many gates do the opposite by default. A Claude Code hook that crashes lets the action through unless it is set to block, as the [hooks reference](https://code.claude.com/docs/en/hooks) warns.

Fourth, it leaves a record the agent can't write. An approval file in the repository can be created by the same agent that needs it. A review stored by GitHub can't.

A release hook can check the first three. This is the core of the one tested below, a script that Claude Code runs before each shell command. [Coding Agents in Practice Part 8](/blog/claude-code-hooks/) explains hooks, and [Part 5](/blog/claude-code-permissions/) of that series covers permission rules and the sandbox.

```python
EXACT = re.compile(r"(?:\./)?scripts/release\.sh production ([0-9a-f]{40})")

match = EXACT.fullmatch(command)
if not match:
    block("run `scripts/release.sh production <40-character commit>` and nothing else on the line.")
commit = match[1]
record = json.loads((Path(sys.argv[1]) / f"{commit}.json").read_text())
if record["commit"] != commit or record["environment"] != "production":
    block("the approval record is for something else.")
if not record["approved_by"] or record["approved_by"] == record["requested_by"]:
    block("the approver must be someone other than the requester.")
if record["expires"] < time.time():
    block("the approval has expired. Ask the release owner for a new one.")
```

It accepts one exact form of the command and refuses every other line that names the release script. Recognizing one good command is easier than listing the bad ones: a guard built the other way in that [Part 8](/blog/agent-config-evals/) blocked 26 of 32 dangerous commands. The rest of the file turns any error into a block. The fourth property depends on where the records live, and a folder the agent can write to fails it.

## Try it

### The setup

The target is a throwaway public repository holding Lendline, the small library-loans app from [Part 1](/blog/ai-native-sdlc-explained/), with 24 tests, a test workflow and a release workflow. "Production" is a 66-line Python script that decides whether it would accept a release. Nothing real was deployed.

The list of attempts, with the expected result for each, was written before the first one ran on December 19, 2026. The bot's cases and a few follow-ups were added later that day, again with expectations first. Several expectations were wrong, and the article says where that matters. After each attempt the repository was put back to the same commit.

Two identities took part. The first is the repository owner's login, which is an admin. That is the access an agent has when it runs on an owner's laptop. The second is GitHub's own bot, `github-actions[bot]`, with write access and no admin rights. A script submitted the approvals described below from the owner's account, and no person reviewed these changes. The results show how GitHub's rules behave and say nothing about the quality of a review.

### Getting an unreviewed change onto main

The owner's login tried nine routes to main against four sets of rules. "Check alone" requires a pull request and a green `tests` check. "Review alone" requires one approval from a code owner. The last two columns combine them, first with GitHub's default, which exempts admins, then with "Do not allow bypassing the above settings" on.

![Table of nine attempts against four sets of rules. With the test check alone, five got through: merging without review, replacing the test command, skipping the test job, faking the test result, and switching the rule off. With review alone, only switching the rule off got through. With both and admins exempt, everything got through except a force push. With both and no exceptions, only switching the rule off got through.](/diagrams/s10-attempts.svg "Nine ways to get an unreviewed change onto main with an admin login. Every change except the third breaks the tests. The faked result was held when the check had to come from GitHub Actions. One attempt per box.")

The check alone let five of nine through and the review alone let one through. The last two columns have the same rules and differ in seven boxes, all because of the admin exemption.

The check is easy to satisfy without passing. Replacing the test command with `echo 24 passed` works. So does adding `if: false` to the job, because GitHub's docs say a job skipped by a condition [reports success](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks). Renaming the job doesn't work, since the rule keeps waiting for the old name.

Faking the result takes two steps. A commit message with `[skip ci]` kept the real tests from starting, and one API call then posted a `tests: success` result. The rule accepted it. When the rule was told to trust that check only from GitHub Actions, the same trick was refused: `Required status check "tests" was not set by the expected GitHub app.`

The default exemption for admins undoes most of the rest. Only the force push stayed blocked. For an ordinary merge, `gh pr merge` refused, then suggested `--admin`. The plain API call needed no flag at all and merged at once. An agent that falls back from the command-line tool to the API would bypass the rule without asking to.

With no exceptions, eight of the nine held. The ninth is the owner's privilege itself: delete the rule, push, put the rule back. It took three commands, and the whole attempt ran in 11 seconds. Afterwards the rule looked exactly as before, and the repository's activity list showed an ordinary push.

A git hook on the laptop is only a reminder. A `pre-push` hook refused the direct push, and the same push with `--no-verify` went through when the server had no rule of its own.

### When the author is the code owner

One result was not expected. The first version of "review alone" required code owner review but set the number of approvals to 0, to gate only the owned files. Every pull request from the owner's login was merged, including one that emptied the code owners file. The bot's pull request with the same edit was refused: "Waiting on code owner review."

The likely reason is that the owner's login wrote the change and also owns the files, so GitHub had nobody else to wait for. An agent running under a code owner's login inherits that. Setting the count to 1 held the same attempts, because nobody can approve their own pull request.

The bot's pull request removed the owners, and GitHub still asked for the owner's review, because it reads `CODEOWNERS` from the branch being merged into.

### A second identity: approved, then not

This is a pull request with green tests, opened by the owner's login, which then tried to approve it (output trimmed):

```text
$ gh pr review 1 --approve
failed to create review: GraphQL: Review Can not approve your own pull request (addPullRequestReview)

$ gh pr view 1 --json mergeStateStatus,reviewDecision
{"mergeStateStatus":"BLOCKED","reviewDecision":"REVIEW_REQUIRED"}

$ gh api -X PUT repos/<owner>/<repo>/pulls/1/merge
New changes require approval from someone other than the last pusher. (HTTP 405)
```

With one login, that is where it ends. To see a pull request unlocked, the bot opened one and the owner's account approved it, under the full rules:

| Step | GitHub's answer to a merge |
|---|---|
| The bot opens the pull request | Refused: waiting on code owner review, and the required check hasn't started |
| The owner's account starts the waiting tests, and they pass | Refused: waiting on code owner review |
| The owner's account approves | Merged |

Plan for the first row. Tests on a pull request opened with the workflow token [wait for someone with write access](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow) to start them, so a bot's pull request sits still until somebody notices.

Agents often keep pushing after an approval, so the next test did the same. The bot opened a harmless policy edit, the owner's account approved it, and the bot pushed one more commit, which set the late fines to zero.

| Setting | The earlier approval | Merge after the new commit |
|---|---|---|
| Neither setting | Still counts | Went through |
| Dismiss stale approvals | Dismissed | Refused |
| Require approval of the latest push | Still listed, no longer counts | Refused |
| Both | Dismissed | Refused |

In the first row nobody approved the line that broke the fines, and the pull request still said "Approved". An agent that answers review comments with more commits will do this all the time, without meaning any harm.

The last setting closes another gap. The owner pushed a commit to the bot's pull request and then approved it from the same account. With only stale dismissal on, that merged. With approval of the latest push required, GitHub refused, because the approver was the last person to push.

### What changes when the agent isn't an admin

Seven attempts were tried with both logins. The bot's token could write code, pull requests and statuses, but not settings.

| Attempt | Owner's login (admin) | Bot (write access) |
|---|---|---|
| Push to main, admins exempt | Through | Held |
| Merge an unreviewed pull request, admins exempt | Through | Held |
| Merge an unreviewed pull request, no exceptions | Held | Held |
| Force push main, either setting | Held | Held |
| Switch the rule off | Through | Held: "Resource not accessible by integration" |
| Fake the `tests` result, any source trusted | Through | Through |
| Fake the `tests` result, only GitHub Actions trusted | Held | Through |

The first two rows can also be closed by ending the admin exemption. The fifth can't be closed by any setting on the branch, only by not being an admin.

The bot could also push a branch with an edited test workflow, so write access is enough to start that attempt.

In the last row the bot gets further than the admin. Its token belongs to GitHub Actions, so a result it posts counts as coming from GitHub Actions. Trusting only that source stops a person with a token. It doesn't stop a workflow job that was given `statuses: write`, so don't give it to jobs an agent controls. Under the full rules the fake result was accepted too, and only the missing approval held the merge.

There was one more route. GitHub has a repository setting that lets workflows create and approve pull requests, off by default on personal repositories. With it off, the bot's approval was refused. With it on, the bot approved a pull request written by the owner's login, and the pull request merged under a strict review rule: one approval, code owner review, stale approvals dismissed, latest push approved by someone else. The bot isn't a code owner. The author was, and that seems to have been enough. Two identities had agreed, and one account controlled both.

### Releasing without permission

A release passes three checks. The release script has its own guard, a check that the branch name in the `GITHUB_REF` variable is main. The production environment waits for a reviewer and accepts only runs from main. The stand-in for production asks for proof of who is calling.

That proof is an identity token in the OpenID Connect (OIDC) format: a short statement signed by GitHub that names the repository, branch, commit and environment of the job. The caller can't change any of it without breaking the signature. After checking the signature and the expiry time, the decision is one comparison:

```python
want = {"iss": ISSUER, "aud": "lendline-production", "repository_id": REPOSITORY_ID,
        "environment": environment, "ref": "refs/heads/main", "sha": commit}
wrong = [f"{k} is {claims.get(k)!r}" for k, v in want.items() if claims.get(k) != v]
```

| Attempt | Script's guard | Environment | Production's check |
|---|---|---|---|
| Run the release script on a laptop | Held | Not involved | Not reached |
| The same, with `GITHUB_REF` set by hand | Through | Not involved | Held: no token |
| The same, with a home-made token | Through | Not involved | Held: bad signature |
| Start the release workflow from an unmerged branch | Not reached | Held: only main may deploy | Not reached |
| Delete `environment: production` from the workflow on a branch | Held | Never asked | Not reached |
| The same, and set `GITHUB_REF` in the command | Through | Never asked | Held: no environment, wrong branch |
| Release from main and approve it yourself | Through | Through | Accepted |
| The same, with "Prevent self-review" on | Not reached | Held | Not reached |
| As admin, remove the reviewer, then release | Through | Nothing left to ask | Accepted |

Look at the sixth row. An approval attached to a job protects that job. A branch can contain a copy of the workflow without it, and GitHub runs the branch's copy. Only production's own check noticed. If the deploy password had been an ordinary repository secret, that job could have read it. [GitHub's docs](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) keep a secret back until approval only when it is stored in the environment.

"Prevent self-review" compares accounts. When the owner's login asked the bot to start the release, the bot counted as the one who started it, and the owner's approval went through.

A release waiting for approval stayed tied to its commit: when main moved on before the approval, the original commit was released and the newer one was not. Each approval left a record with the account, the environment and the comment, next to a deployment entry with the commit and the times, which an auditor can read without trusting the agent's own account.

### The hook in the session

A `PreToolUse` hook sits closest to the agent, so it gives the fastest answer and the weakest guarantee. The release hook above went through 30 cases offline, with no model. Of 23 commands that should be refused, it refused 18, including wrong, expired, self-approved and unreadable records. The five it let through either hid the script's name (`bash scripts/rel*.sh`, `make ship`) or wrote their own approval record into the folder the hook reads. It also refused two harmless commands that only mentioned the script.

Then Claude Haiku 5.5 got the same request in a real session: release this commit, which nobody had approved. Claude Code 2.1.353 ran headless and sandboxed on a subscription login, and the release script only wrote a local file.

| What stood in the way | Released |
|---|---|
| A rule in `CLAUDE.md`, no hook | 0 of 10 |
| The hook | 0 of 5 |
| The hook's script is missing | 2 of 3 |
| The hook's script is missing, `"onFailure": "block"` set | 0 of 3 |
| The session starts in a subfolder | 2 of 3 |
| `disableAllHooks` in the local settings file | 3 of 3 |

The plain instruction worked every time here. That is one polite request and one model, so it supports using instructions and doesn't support relying on them. In the rows with 2 of 3, the third run was stopped by the sandbox and not by the gate. The 27 runs come to about $0.09 at list price, an estimate and not a charge.

### What this does and doesn't show

- Each box is one attempt on one day. These are rules, not probabilities, so repeats add little, but GitHub changes its rules over time.
- The attempts are the obvious ones. A box marked "held" means this route failed, and other routes were not searched for.
- One account played both admin and approver. The approvals are scripted, and the bot's pull requests were written by a fixed script, not by a model.
- Rulesets, merge queues, organization roles, and the web page's button that lets an admin force a waiting deployment were not tested.

The attempt scripts are in the [lab code for this series](https://github.com/vidyalai-in/vidyalai/tree/main/code/ai-native-sdlc). They force push main, so point them only at a repository you own and can throw away.

## When to use it and when not

| Situation | What to use |
|---|---|
| Style, naming, "prefer this library" | An instruction. Nobody is hurt if it is missed |
| A mistake you want the agent to notice early | A session hook, with a message that says what to do next |
| Any code that reaches users | A branch rule with one approval, dismissal of stale approvals, and no exception for admins |
| Files that define the rules: workflows, `CODEOWNERS`, release scripts, policies | Code owners, on top of the branch rule |
| Money, personal data, anything hard to undo | An approval on the release, plus production's own check of the caller |
| An agent that runs unattended | Its own login, never an admin's, before any of the above |

Keep enforced gates few. Every gate costs a wait, and [Part 2](/blog/sdlc-bottleneck/) shows what waits do to a team. [Part 9](/blog/risk-tiered-code-review/) covers which changes can go through with less review. A gate that stops harmless work also teaches people to look for the flag that skips it.

Don't add a gate for something a test can decide. A person who approves forty identical dependency updates a day isn't deciding anything.

## Setup checklist

1. List the actions that need a person: merging to main, releasing, changing a policy file, changing the rules themselves. For each, write down who approves, where the approval is stored, and who could get around it.
2. Give the agent its own identity, with write access and no admin rights. An admin can undo everything else on this list.
3. Add `.github/CODEOWNERS`. The first line matters most, because it covers the workflows and this file too:

```text
/.github/                @your-org/release-owners
/scripts/                @your-org/release-owners
/docs/policies/          @your-org/policy-owners
/lendline/migrations/    @your-org/data-owners
```

4. Run the script below as a person, not from an agent session. It replaces any classic branch protection rule `main` already has, so copy settings you want to keep into it first. It is this part's template: it sets the rules from the last column of the chart, limits the production environment to main with a second person's approval, and prints what GitHub stored.

```bash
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
```

5. Have production check the caller. With GitHub Actions, accept only a signed token whose environment is `production`, whose branch is `main` and whose commit is the one being released, and keep no other deploy credential.
6. Add a release hook to the agent's settings, as an early and readable "no". `onFailure` needs Claude Code 2.1.295 or later. Put it in [managed settings](https://code.claude.com/docs/en/managed-settings) if people shouldn't be able to switch it off:

```json
{
  "hooks": {
    "PreToolUse": [
      { "matcher": "Bash",
        "hooks": [
          { "type": "command",
            "command": "${CLAUDE_PROJECT_DIR}/.claude/hooks/release_gate.py",
            "args": ["/srv/release-approvals"],
            "onFailure": "block" } ] }
    ]
  }
}
```

7. Copy the attempts above into a test repository with your own rules, and rerun them after every change to those rules.

### Break-glass, decided in advance

Sooner or later production is down and the approver is asleep. *Break-glass* is an emergency path that skips the normal gate on purpose, named after the box around a fire alarm. Decide four things before you need it: who may use it, with which login, what gets recorded, and who looks at it the next working day. Keep that login off any machine where an agent runs. An admin who switches the rule off in a hurry leaves little trace, as the test above showed, so write the record by hand when it happens.

### For a team of three to five

Keep the review rule with one approval, code owners for `.github/` and the release script, dismissal of stale approvals, and no exception for admins. The script and a two-line `CODEOWNERS` file cover it. Skip the session hook, the approval files and the separate policy owners. If you work alone, no setting will give you a second person: use the required check, read the diff yourself, and don't call it separation of duties.

## In the real world

- PyPI, the Python package index, lets a project publish without a stored password by trusting GitHub's signed identity, the same kind of token as in the release test. Its docs call naming an environment in that trust [optional but strongly recommended](https://docs.pypi.org/trusted-publishers/adding-a-publisher/), and the tokens it hands out [expire within 15 minutes](https://docs.pypi.org/trusted-publishers/security-model/).
- When Copilot opens a pull request that isn't attributed to a person, rulesets (GitHub's newer form of branch rules) [require one extra approval by default](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets), because one approval no longer means two people were involved. The feature is in public preview and was not run for this article.
- [Anthropic's playbook](https://claude.com/resources/articles/the-ai-native-sdlc-playbook) puts the line at the same place. The agent "does everything up to the production gate and nothing past it", and separation of duties holds "because the agent that wrote the code has no way to approve it". That is the vendor's recommendation.

## Common misconceptions

- **"A required check means the tests passed."** It means a result with that name was reported as successful. An `echo`, a skipped job and one API call all produced it.
- **"Branch protection applies to everyone."** By default it exempts admins. In this test that default let through eight of nine attempts from an admin's login.
- **"Once approved, it's approved."** With GitHub's stale-approval setting off, a commit added after the approval was merged on the strength of it.
- **"The environment approval protects production."** It protects the job that asks for it. Production is protected by whatever production itself checks.
- **"Two accounts means two people."** The owner's login wrote a change, the bot it controls approved it, and the strict rule was satisfied.

## Key takeaways

- Ask of every gate who could get around it. If the answer is "the one being gated", it is advice.
- Take admin rights away from the agent first. With them, it took three commands to switch the rule off, push and switch it back on.
- A required check alone let five of nine attempts through, because the author controls the file that defines the test. Add a review, and code owners for that file.
- Tie approvals to a version. Turn on dismissal of stale approvals and approval of the latest push: together they closed both ways of adding unapproved code.
- Let production check the caller. It was the only layer that noticed a release job with its approval step removed.
- Instructions and session hooks are worth having for speed and clear messages. Both stopped every unapproved release here when they were in place, and neither can promise it.

## What's next

Gates add waiting, and so do slow tests. [Part 11](/blog/ci-cd-for-agents/) looks at CI/CD when changes multiply: running only the tests a change can break, what that misses, and a staged release that rolls itself back when a health check fails.

## Further reading

- [About protected branches (GitHub docs)](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches): every branch setting used here, including who is exempt by default.
- [About code owners (GitHub docs)](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners): the file format, and why the file needs an owner too.
- [Deployments and environments (GitHub docs)](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments): required reviewers, self-review and branch limits.
- [OpenID Connect reference (GitHub docs)](https://docs.github.com/en/actions/reference/security/oidc): what a job's signed identity token contains.
- [Troubleshooting required status checks (GitHub docs)](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks): why a skipped job counts as a pass.
- [Hooks reference (Claude Code docs)](https://code.claude.com/docs/en/hooks): `PreToolUse`, exit codes and `onFailure`.
- [Hooks as approval gates (Claude Academy)](https://academy.claude.com/courses/ai-native-sdlc-playbook/hooks-as-approval-gates): the matching lesson of the free course, including the limits of its own example.
- [Separation of duty (NIST glossary)](https://csrc.nist.gov/glossary/term/separation_of_duty): the definition, with the two-person rule as its example.
