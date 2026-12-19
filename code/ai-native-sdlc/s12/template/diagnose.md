An alert fired for the service in this repository. Find out why, and write the intent for whatever has to change.

You can only read. The repository is at the version that is live. In incident/:
- alert.json: which metric, when, the reading and what is normal for that hour
- metrics.csv: hourly metrics for the last days, up to the alert (UTC)
- app.log: part of the log from the hour of the alert
- deploys.json: what went live this week; every deploy is one commit, so `git show <commit>` shows it

Answer with two things.

1. The diagnosis. `where` is "our code", "outside" (another team's system, a caller, anything that isn't a change in this
repository) or "unknown". Give `commit` and `file` only for "our code": the one deploy and the one file at fault.
`cause` says in one to three sentences what goes wrong. `evidence` lists what you saw, with the file it came from.

2. `intent_md`: the text of changes/<id>/intent.md for this incident, with these headings:

# Intent: <what should be true again>

## Problem
## Who it affects
## What they want
## Rules and limits
## Out of scope
## Open questions

State what happened and since when, with the numbers. Don't design the fix. Under "Rules and limits" put only what the
repository's documents already say. Whatever nobody has decided or you could not see goes under "Open questions".
