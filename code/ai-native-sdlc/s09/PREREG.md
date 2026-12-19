# Part 9 demo plan, written before any outcome was joined to any pull request

Known beforehand: Part 3's published totals per repo (reverted, or reverted/named as a cause, per 1,000). Not known: which
pull requests they are, or anything about them. Size and file-count distributions were read to set the size limits.

Population: Part 3's quality cohort in four repos that make Python tools: home-assistant/core, pandas, sqlglot, uv (uv is mostly
Rust). Opened 2026-07-01 to 2026-10-31, merged to the default branch within 19 days of opening, so each has 30 more days to go
wrong before the data was read on 2026-12-19. Pull requests by bots count. Pull requests titled as a revert are left out: they
are the repair.

Bad pull request: within 30 days of its merge it was either
 (a) reverted (Part 3's detection, s02_history.py), or
 (b) named by a later merged pull request as the cause of a bug, regression or breakage. Part 3 finds candidates with a pattern;
     here each candidate is kept only if the later pull request's text says the earlier one caused a problem. Text that only says
     where a feature came from is dropped. The AI writing agent labels these before any tier is computed.

Sample for the model: every bad pull request (a random 65 if there are more), plus 62 of the others: core 36, uv 12, pandas 8, sqlglot 6
(seed 20261219). 26 of the sample (13 bad, 13 others, random) get a second run. Haiku 5.5, one pull request per run, no tools.
A run that returns no valid tier is repeated once, then counted as "not fast-tracked".

What a classifier sees: title, description, file list with line counts, diff cut at 24,000 characters. Removed first: HTML comments,
user names, and every line that mentions an issue or pull request with a higher number than its own, because that was written later.
The rule script sees only paths and line counts, and runs on the whole population.

Classifiers: (a) rules: risk_tier.py + policies/<repo>.toml. (b) Haiku: prompt.md + policies/<repo>.txt. (c) the stricter of the two.
Fast-tracked = tier "low" = may merge without a second person. Files are frozen in FROZEN.sha256 before the join.

Report: share of bad ones fast-tracked against the share of the others fast-tracked, per classifier. Model shares over all pull requests are
reweighted by repo and outcome to the population. Intervals: Wilson for plain counts, stratified bootstrap for reweighted ones.
Also: the same for reverted ones only; agreement between two runs; a reading of the bad ones that were classed as low.
Reference: a tier that carried no information would fast-track the same share of both groups.
