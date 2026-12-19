---
title: "From Incident Back to Intent: Alerts, Diagnosis and the Next Change"
description: "How a production alert becomes the next intent.md: alert bands that survive quiet nights, a read-only agent diagnosis, and who may act on it. Measured."
slug: "incident-to-intent"
category: "software-delivery"
tags: ["software-delivery", "agents", "observability", "statistics", "claude-code"]
series: "ai-native-sdlc"
seriesOrder: 12
pubDate: 2027-01-23
---

## TL;DR

The last stage of delivery watches production and turns what it finds into the next `intent.md`. Both halves were measured on a simulated library service. The alarm: on four healthy metrics, the textbook three-sigma rule raised 42 false alarms a month, the same rule with drift checks 84, and a rule that compares each hour with the same hour on similar days raised 4. The diagnosis: given the metrics, a log, the week's deploys and the code, a read-only Claude Haiku 5.5 named the faulty deploy in 40 of 40 runs, and in 26 of 30 without the code. That test was easy, with ten planted faults of one change each in an 800-line app, plus three incidents caused elsewhere. The write-ups were less reliable than the diagnoses: 46 of 52 draft intents held at least one statement the evidence didn't support. So check the draft before anyone builds on it.

## Why it matters

In a simulated library service where nothing was broken, the textbook alarm rule went off almost every morning. The service sends its reminders in one job a day, and a rule that expects steady readings took each healthy run for an incident, about 27 times a month.

When the same job really did send twice as many messages, the rule raised a new alarm in only 14% of 1,000 trials.

That matters more once an alert can start an agent. A false alarm wired to a model starts a run and puts a document in someone's queue. And when the alarm is right, the agent has a harder question in front of it: which of this week's deploys caused this, if any?

## The intuition

A night guard who has worked in the same building for years doesn't react to every sound. Footsteps at nine in the morning are people arriving. The same footsteps at three are worth a look. The guard walks over, writes down the time and what was open, and phones the owner. Rewiring the alarm panel is somebody else's job.

The guard compares with what is normal for the hour, looks before touching anything, and leaves a note that the day shift can act on.

The analogy breaks in one place. A guard notices things that weren't on the list, while a script sees only the metrics you gave it.

## Step 1: decide what counts as unusual

A *control band* is a range around a metric's normal level. Readings inside it are left alone, and a reading outside it starts something. Anthropic's [course lesson on this stage](https://academy.claude.com/courses/ai-native-sdlc-playbook/closing-the-loop-on-metrics) uses the classic version: the mean of the last 30 days, plus one, two or three sigma. *Sigma* is the standard deviation, the usual distance between a reading and the mean.

If a steady metric follows a bell curve, one reading in 741 lands above three sigma by chance. With 720 hourly readings a month, that is about one false alarm a month, which is the lesson's own arithmetic.

*Run rules*, meant for slow trouble, look at several readings together. The [Western Electric rules](https://www.itl.nist.gov/div898/handbook/pmc/section3/pmc32.htm), made for factory control charts, also raise a signal when two of three readings in a row are above two sigma, four of five are above one sigma, or eight in a row sit on one side of the mean. The handbook of NIST, the US standards institute, says false alarms then go from one in 371 points to about one in 92, counting both sides of the mean, even when every assumption holds.

### When the bell curve doesn't hold

Service metrics break the assumptions in ordinary ways. This table counts hours flagged per month on simulated readings with no fault in them, 2,000 simulated months per row:

| Readings | Hours above 3 sigma | Hours flagged by the four rules |
|---|---|---|
| Bell curve, every hour independent | 1.0 | 6.7 |
| Bell curve, each hour close to the last | 1.0 | 82 |
| Bell curve plus a daily cycle | 0.3 | 68 |
| Skewed, like response times | 11 | 16 |
| Small counts, two an hour on average | 3.7 | 14 |

The first row matches the theory. The others show what real metrics do to it. At four in the morning an error rate rests on a few dozen requests, so one failure looks like a disaster. And eight hours in a row above the mean is a normal afternoon.

### Compare with the same hour

Two changes fix most of it. Compare a reading with the same hour on similar days, so that mornings are judged against mornings. And replace the mean and sigma with the median and the *median absolute deviation* (MAD), the middle one of the distances from the median. One bad day moves a median hardly at all.

An example from the second test below: at 14:00 on each of the last 12 weekdays, the service had queued this many messages:

```text
29  128  253  269  271  278 | 311  339  340  341  356  380    median 294.5
distances from 294.5, sorted: 16.5 ... 44.5 | 45.5 ... 265.5   MAD    45
spread = 1.4826 × 45 = 66.7      (1.4826 makes it comparable to a sigma)
today: 699, so (699 − 294.5) / 66.7 = 6.1 spreads above normal
```

Keep the rule a script, with no model in it, as the lesson also advises. Then you can test it on last month's data.

## Step 2: decide what an alert may start

An alert can go to a pager, to a queue, or nowhere. Google's [SRE book](https://sre.google/sre-book/monitoring-distributed-systems/) (SRE is site reliability engineering, the practice of running services) sets the bar for the first: "Every page should be actionable." The rest can wait for morning as tickets.

A read-only agent adds a cheap step between the two. It can look into any alert at once and attach the evidence to the page or the ticket.

| Action | Who may start it | Why |
|---|---|---|
| Read metrics, logs, deploys and code, and write up a diagnosis | The script, at any hour | Nothing changes if the answer is wrong |
| Run an approved runbook, such as rolling back the last deploy | The person on call; a script only after many correct rehearsals | It is reversible, but it can hide or worsen the problem |
| Change code, data or settings | The normal path: intent, spec, pull request, review | A diagnosis is a claim, and review is where claims get checked |

A *runbook* is a written procedure for one situation. Approve it in advance, on a quiet day. Let a script check the conditions, not the model. "A deploy went live within six hours before the metric moved, and it changed no table" can be read from the deploy log. [Part 10](/blog/approval-gates-agents/) tests how well such limits hold against an agent that can run commands, and [Rolling Back a Bad Prompt Change](/blog/prompt-rollback-production/) covers the rollback itself.

![Flowchart. Hourly metrics go to a script that compares each reading with the same hour on similar days. A normal reading goes back to the start. A reading far above normal starts a read-only agent run that looks at metrics, log, deploys and code, and leaves a diagnosis and a draft intent.md. The on-call engineer then chooses: fix now or later, which leads to a spec, plan and pull request with a regression test; stop the damage with an approved runbook such as a rollback; send a message to the other team if the cause is outside our code; or, for a false alarm, change the band in a pull request.](/diagrams/s12-alert-loop.svg "From a reading to a decision. The script and the agent run without a person; everything after the diamond needs one.")

## Step 3: run the diagnosis read-only

Give the agent what an engineer would open first: the alert with its normal value, a few days of metrics around it, a piece of the log, the list of deploys, and the repository at the version that is live. One commit per deploy shows exactly what changed.

In Claude Code, a locked-down run looks like this (the prompt and the schema are in the lab code):

```bash
claude -p "$(cat ops/diagnose.md)" \
  --permission-mode dontAsk \
  --tools "Read,Grep,Glob,Bash" \
  --allowedTools "Bash(git log *)" "Bash(git show *)" "Bash(git diff *)" \
  --json-schema "$(cat ops/diagnosis.schema.json)" --output-format json > diagnosis.json
```

`--tools` removes the editing tools. `dontAsk` then denies whatever would need a permission prompt, while read-only commands still run ([permission modes](https://code.claude.com/docs/en/permission-modes)). `--json-schema` makes the answer a fixed set of fields, so the next script can file it ([headless docs](https://code.claude.com/docs/en/headless)). If you use the Bash sandbox, switch off its auto-allow setting here, or sandboxed commands run without asking.

Don't add `Read`, `Grep` or `Glob` to the allowed list. They already work inside the folder, and a bare name [also allows paths outside it](https://code.claude.com/docs/en/permissions). The runs in this article made that mistake, and one of 104 searched the folder above its own. In a small check afterwards, both runs with the bare names could read a file next door, and both runs with the command above were refused. [Coding Agents in Practice Part 5](/blog/claude-code-permissions/) explains these controls.

A log contains text that strangers wrote. [Part 13](/blog/securing-ai-sdlc/) shows what a planted line can do. A run that can't write is the first defense.

Ask for four things: what moved and since when, the cause with the evidence for it, the runner-up and what speaks against it, and what the agent could not see. "Outside our code" and "unknown" have to be allowed answers.

## Step 4: turn it into an intent, a test and an eval case

The diagnosis says what broke. The intent says what should be true again, in the format from [Part 4](/blog/intent-md/): problem, who it affects, what they want, rules and limits, out of scope, open questions. Here the metrics and the repository's own documents play the requester. It still holds no fix, and nothing stated as decided that nobody decided. The service owner then accepts it, schedules it, or closes it with a reason.

Each fixed incident should also leave a test in the product's suite, one that fails on the faulty version. This one comes from an incident in the demo, where a job sent everything twice:

```python
def test_the_second_call_of_a_job_sends_nothing(lib):
    """Incident 2026-12-09: the scheduler's routine second call sent every reminder again."""
    lib.loan(lib.member())
    lib.clock.advance(days=19)
    first = lib.api.post("/jobs/reminders", staff="scheduler").data
    second = lib.api.post("/jobs/reminders", staff="scheduler").data
    assert (first, second) == ({"sent": 1}, {"sent": 0})
```

It passes on the three versions before the faulty deploy and fails on that one and the two after it.

If an agent wrote the faulty change, add an eval case as well. The test protects the product from this bug; the eval checks whether your agent setup would make the same mistake when asked again. [Part 8](/blog/agent-config-evals/) shows how to build one.

## Try it

The second of these two tests ran Claude Code on a subscription login. The service, faults, traffic and grading rules were written for this article by the AI writing agent, with no human review.

### Which rule raises the alarm?

The test simulates hourly readings of four metrics of Lendline, the series' library-loans service: error rate, p95 latency (the time that 95% of requests stay under), calls to an old catalogue system per request, and reminders sent. Traffic follows the hour and the day of the week, nights are quiet, and some hours are slow for no reason. No model is involved.

Three rules watched the same 1,000 simulated months per metric, looking for high readings only: plain three sigma over 30 days, three sigma with the Western Electric run rules, and the same-hour median rule from Step 1 over six weeks. Its limits were set on separate data: one reading 6 spreads above normal, or four in a row above 3. Then each month ran again with a fault in it: a step (the level jumps and stays), a drift over seven days, or a spike of three hours.

![Bar chart of false alarms a month and faults caught, for three alert rules on four metrics. Error rate: plain three sigma 10.8 false alarms, with run rules 12.9, same-hour median 0.5. Latency: 3.5, 21.0 and 3.5. Catalogue calls: 0.7, 22.2 and 0.0. Reminders: 27.5, 27.5 and 0.0. Steps, drifts and spikes are nearly all caught by all three rules on the first three metrics, except that the median rule catches 83% of error-rate spikes against 96% and 98%. On reminders the sigma rules catch 14% of steps, 62% of drifts and 7% of spikes, and the median rule 81%, 81% and 94%.](/diagrams/s12-alert-rules.svg "False alarms on healthy data, and the share of seeded faults that raised a new alert. 1,000 simulated months per metric.")

Across the four metrics, the plain rule raised 42 false alarms a month, the run rules 84 and the same-hour median 4. (Readings flagged within six hours of each other count as one alarm.)

On the error rate, 83% of the plain rule's false alarms fell in the eight quietest hours, typically two failed requests out of about 50. The run rules fired nearly every day on latency and catalogue calls, on ordinary afternoons.

The median rule isn't better at everything:

- It is slower on a drift. It took 62 to 90 hours on the first three metrics, against 19 to 37 for the run rules.
- It missed 17% of the three-hour error spikes, where the plain rule missed 4%. Those fell in quiet hours, when it waits for more evidence.
- On latency it raised as many false alarms as the plain rule, 3.5 a month, because the slow hours are random.

A rule that rings more also catches more, so the limits were then moved until each rule raised about one false alarm a month. Now the plain rule caught 64% of steps in the error rate and 82% in latency, and the median rule all but a handful of either. On catalogue calls and reminders there was no real difference. On the reminder job, widening the plain limit to about 6.4 sigma was enough.

With one old 12-hour outage left in the history, the plain rule caught 3% of error-rate steps instead of 100%, since the outage had inflated sigma. The median rule went from 99.5% to 92%. So cut past outages out, as the lesson also says.

### Does the agent find the cause?

For this test, the AI writing agent extended a copy of Lendline with scheduled jobs, reports and a title cache, and wrote 13 incidents. Each is a week with four or five deploys, at most one of them at fault:

- In ten weeks, one deploy does what its title says and breaks something on the way. One moves reminders to new message names, for example, and leaves the check for duplicates looking for the old ones.
- In three weeks, nothing in the code is at fault: another team's catalogue turns slow, one account crawls the site, or the scheduler never calls the jobs. Innocent deploys went out in those weeks too, twice within an hour of the trouble.

The app's code, its database and its locks are real; the traffic, the clock and the response times are simulated. Every week ran twice with the same traffic: the alert fired in all 13 with the cause and in none without it. The app's own tests passed at every deploy.

A run got the alert, seven days of hourly metrics, 120 to 156 log lines, the deploy list and the repository, all read-only. A second arm got no repository, so it knew the deploys only by title and time. Claude Haiku 5.5 did each incident four times with the code and three times without, and Claude Sonnet 5.5 once with it, in Claude Code 2.1.353 at default effort with the sandbox on and no network. A script graded the cause against the known answer, by rules written before the first run.

| Measure | Haiku, with code | Haiku, no code | Sonnet, with code |
|---|---|---|---|
| Named the faulty deploy (10 incidents) | 40 of 40 | 26 of 30, 87% (67-100) | 10 of 10 |
| Named the faulty file too | 40 of 40 | not possible | 10 of 10 |
| Said the cause was outside (3 incidents) | 10 of 12 | 6 of 9 | 3 of 3 |
| Blamed an innocent deploy | 0 of 52 | 2 of 39 | 0 of 13 |
| Said "unknown" | 2 of 52 | 5 of 39 | 0 of 13 |
| List-price estimate per run | $0.015 | $0.009 | $0.209 |
| Average time per run | 69 s | 46 s | 42 s |

The bracket is a 95% interval from resampling the incidents. Dollar figures are the command-line tool's list-price estimates, not charges.

![Table of 13 incidents and how often each approach found the cause. Haiku with code was right 4 of 4 times on every incident except the scheduler that never called the jobs, where it was right 2 of 4 times. Haiku without code was right 3 of 3 times on ten incidents, 2 of 3 on the time zone fault, and 0 of 3 on both the job that sends everything twice and the scheduler that never called. Sonnet with code was right once of one on all 13. Blaming the newest deploy is right for 3 of the 13.](/diagrams/s12-diagnosis.svg "Correct diagnoses by incident. The last column is a rule of thumb, not a model: blame whatever went live last.")

With the code in reach, this test was too easy to rank the models: each fault was one change in an app of 800 lines. The usual shortcut, blaming the last deploy, would have been right in 3 of 13.

Without the code, titles and times were usually enough, because most metrics jumped soon after the deploy or at the next run of a job. They failed on the job that sent everything twice: two of three runs blamed a deploy from 25 minutes before the job ran, a harmless change titled "Jobs: log the run date with the result." The faulty one had gone out the evening before, under a title about message names.

The hardest incident was the scheduler that never called, where the evidence is a line missing from the log. Haiku said "outside" twice and "unknown" twice, with low confidence in three of the four. In one miss it wrote that it "could not read those diffs (git show was denied)": it had put the command in a shell loop, which the permission rules refuse, and didn't try it alone.

Its stated confidence was a fair guide: with the code, all 49 answers marked medium or high were right, and one of the three marked low.

### What the intent files said

All 104 files had the six headings in order and gave the alert's numbers, and none told the reader how to change the code. Sonnet 5.5, told the true cause and given the same evidence, then checked every statement in them. It found the problem stated correctly in 51 of Haiku's 52 files written with the code at hand.

It also found at least one statement the evidence didn't support in 46 of those 52 (88%), 94 in all. The writing agent sorted them:

| Kind of unsupported statement | Count | Example |
|---|---|---|
| A number or log line misread | 44 | Latency was "113 to 193 ms in every earlier hour"; the range was 82 to 373 |
| An effect or an owner that no file mentions | 30 | Desk staff "have to explain it at the desk" |
| Another wrong claim about code or documents | 20 | A history page listed as affected, although it never calls the catalogue |

Most are small, but whoever writes the spec will read them as settled. The writing agent compared 16 of the 94 with the files, and the judge was right about all 16.

Sonnet's own files had such a statement in 3 of 13, but there the judge and the author are the same model.

The files were also long, 700 words at the median, and 43 of Haiku's 52 cite the privacy, audit or API policy, mostly rules that the incident doesn't touch. The prompt invited that by asking for what the documents already say. [Part 4](/blog/intent-md/)'s rule is better: don't copy policies, because they apply anyway.

### What this does and doesn't show

- The same AI agent wrote the faults, the harmless changes and the grading rules. Real incidents overlap, start slowly and hide in systems far larger than this one. A published benchmark with those features, covered below, has much lower scores.
- Thirteen incidents is a small set. The 40 of 40 comes from ten incidents, and only three have outside causes.
- The agent was handed the right evidence, already cut to size. Finding it is a large part of the real job.
- The run that searched outside its folder saw other copies of the app, but nothing about the incident. Its answer was "unknown" and counts as a miss.
- Five uncounted pilot runs were all right, so the arm without code replaced a planned arm with extra checking instructions.
- The alert numbers depend on the simulated shapes.

To run it yourself, sign in with your own account (`claude`, then `/login`) and use the [lab code for this series](https://github.com/vidyalai-in/vidyalai/tree/main/code/ai-native-sdlc). The second test came to about $7.73 at list price, with the pilot, the judge and the permission check.

## When to use it and when not

Use the seasonal rule for any metric with a daily rhythm, and plain sigma for something steady, such as the duration of the same nightly build. If a metric jumps about for no reason, require several high hours in a row, or pick another metric.

Start a diagnosis run on every alert once the alerts are mostly true. In the demo a run cost about 1.5 cents and a minute.

Let the agent act only where all of these hold: the action is reversible, it has been rehearsed this quarter, a script can check the conditions, and somebody is told. Keep it read-only for anything that touches data, money or messages to people.

Skip the whole setup if you release once a month and somebody reads the error log each morning.

## Setup checklist

1. Pick three or four metrics whose movement would make you stop what you're doing. Export six weeks of hourly readings, with past incidents as `null`.
2. Run the rule over that history before you connect it to anything. Look at each alert. If most were nothing, adjust the limits now.
3. Use a rule that compares like with like. This is the core of `bands.py`, the script from the first test. It needs `import statistics` and `from datetime import timedelta`; the lab code has the whole 44-line file:

```python
WEEKS, FLOOR = 6, 0.05              # the spread is never taken as less than 5% of normal


def score(start, readings, i, requests=None, min_spread=1e-9):
    """How many spreads reading i is above the median for its hour, with weekdays and weekends kept apart."""
    weekend = lambda k: (start + timedelta(hours=k)).weekday() >= 5
    past = [readings[k] for k in range(i - 24, max(i - WEEKS * 168, 0) - 1, -24)
            if weekend(k) == weekend(i) and readings[k] is not None]
    if len(past) < 8 or readings[i] is None:
        return 0.0, None            # too little history to judge
    normal = statistics.median(past)
    spread = 1.4826 * statistics.median(abs(r - normal) for r in past)
    chance = 0
    if requests:                    # a rate from few requests jumps about by chance alone
        usual = statistics.mean(r for r in readings[max(i - WEEKS * 168, 0):i] if r is not None)
        chance = (usual / max(requests[i], 1)) ** 0.5
    return (readings[i] - normal) / max(spread, FLOOR * normal, chance, min_spread), normal
```

4. Write down who may do what. The template below is the one file to copy.
5. Start the diagnosis run from the same scheduled job, with the command from Step 3, and file its answer where the person on call looks first. For the first month, let it write and nothing else.
6. Rehearse one runbook in a test environment.
7. Once a month, count alerts, false alarms, diagnoses that held up, and intents that became merged fixes.

The template, `ops/response.yaml`, was written for this series. `bands.py` doesn't load it, so whoever wires up the job has to connect the two:

```yaml
# ops/response.yaml: what is watched, what normal means, and what may happen without asking.
# Change it only in a pull request, approved by the service owner.
service: lendline
owner: service owner, named in the on-call rota

metrics:
  error_rate:      {unit: share of requests, rate: true, min_spread: 0.001}
  p95_ms:          {unit: milliseconds, min_spread: 15}
  messages_queued: {unit: messages an hour, min_spread: 15, also: "no job run by 15:00 UTC on a working day"}

tiers:                                  # spreads above the median for the same hour; see bands.py
  diagnose: {above: 6, or: "4 hours in a row above 3", does: "start a read-only run and file its answer"}
  act:      {above: 10, does: "the same, and page the person on call"}

diagnosis_run:
  may_read: [this repository, the metrics, the log without member names, the deploy list]
  may_write: nothing
  leaves: [a diagnosis, a draft changes/<id>/intent.md]
  must_say: [what moved and since when, the runner-up, what it could not see]

runbooks:                               # approved in advance; anything not listed needs a person
  rollback-last-deploy:
    approved_by: release manager
    approved_on: 2027-01-20             # runs out after 90 days without a rehearsal
    last_rehearsed: 2027-01-20
    started_by: person on call
    only_if: [a deploy went live in the 6 hours before the metric moved, it changed no database table]
    then: check after 15 minutes that the metric is back to normal, and stop if it isn't

after_every_incident:
  - the intent is accepted, scheduled, or closed with a reason
  - a test in the product's suite that fails on the faulty version
  - a band changed here, if the alert was late or false
```

A scheduled GitHub Actions job can run the script and the agent. An alerting system can also start a Claude Code [scheduled task](https://code.claude.com/docs/en/routines) through its API trigger: the alert text arrives marked as untrusted data, so the saved prompt has to say what to do with it. Those tasks are a research preview and were not run here.

### For a team of three to five

Watch two metrics, such as the error rate and one number users would notice. Skip the tiers and the runbook file: every alert starts a read-only run, and its answer goes to your shared channel. Still check the rule against last month's data before you switch it on, and add a test for each incident you fix.

## In the real world

- An Anthropic engineer [describes](https://claude.com/resources/articles/ai-ci-cd-on-call) how Claude Tag, which puts Claude into a Slack channel, is the first responder for failures in the company's build system. The company reports a first evidence-based analysis a median of 14 minutes after an incident opens. It also says Claude "doesn't always get it right the first time," without a figure.
- The [on-call kit](https://github.com/anthropics/oncall-kit) published with that post draws the same line: "Humans decide what to mitigate and when."
- [ORCA-bench](https://arxiv.org/abs/2607.28545) (July 2026, a preprint) is a much harder test than the one above: 1,079 tasks on six days of recorded metrics, logs and traces, with several faults at once and vague user reports. The best of five agents found the root causes in 25.3% of the medium tasks and 10.0% of the hard ones. The weakest named a cause that matched nothing real in 40% of its reports. Taking the source code away cost every model 9 to 16 points.
- [OpenRCA](https://proceedings.iclr.cc/paper_files/paper/2025/file/d29b8d53678015079e1d245c023e49d2-Paper-Conference.pdf) (ICLR 2025) used 335 failures from three enterprise systems, without source code. Its best agent, with a 2024 model, solved 11.34%.
- Google's [SRE workbook](https://sre.google/workbook/alerting-on-slos/) asks a different question: how fast are we using up the errors we agreed to allow this month? It suggests paging at 2% of that budget in an hour or 5% in six hours, and a ticket at 10% in three days. If you have such a target, start there for errors.

## Common misconceptions

- **"Three sigma means one false alarm a month."** That holds for steady, bell-shaped, independent readings. On four ordinary-looking service metrics the same rule raised between 0.7 and 27.5 a month.
- **"More rules catch more problems."** The run rules did find slow drifts sooner, in 19 to 37 hours against 47 to 67 for plain three sigma. They also rang nearly every day on healthy latency and catalogue calls.
- **"The last deploy did it."** In this set the newest deploy was the cause in 3 of 13 incidents, and both false accusations fell on the newest one.
- **"If the agent can't find the cause, the run was wasted."** An "unknown" with a list of what was checked is a head start. Haiku said it seven times in the demo, six of them with low confidence.
- **"The incident is closed when the metric recovers."** A rollback brings the number back. The faulty change is still in somebody's branch, and nothing yet stops it from shipping again.

## Key takeaways

- Judge a reading against the same hour on similar days. In the simulation that cut false alarms from 42 a month to 4, with nearly the same faults caught.
- Test your alert rule on your own last six weeks before it can start anything.
- A read-only agent with the code named the faulty deploy in 40 of 40 runs on ten small incidents. Without the code it was 26 of 30.
- Allow "outside our code" and "unknown" as answers, and ask for the runner-up.
- Check the numbers in the draft intent. 46 of 52 files held at least one statement the evidence didn't support.
- Let the agent read and write up. Acting on it stays with a person, or a runbook that a person approved.

## What's next

A production log can carry text that outsiders wrote, and every other stage reads such text too. [Part 13](/blog/securing-ai-sdlc/) follows that text from stage to stage: who can put words in front of each agent, what the agents did with harmless planted instructions, and which limits held whatever the words said.

## Further reading

- [Closing the loop on metrics (Claude Academy)](https://academy.claude.com/courses/ai-native-sdlc-playbook/closing-the-loop-on-metrics): the matching lesson of Anthropic's free course, with its own detection script and tiers.
- [Run Claude Code programmatically (Claude Code docs)](https://code.claude.com/docs/en/headless): `claude -p`, JSON schemas and allowed tools.
- [Choose a permission mode (Claude Code docs)](https://code.claude.com/docs/en/permission-modes): what `dontAsk` denies and what it lets through.
- [Claude on call (Malhotra, Anthropic, 2026)](https://claude.com/resources/articles/ai-ci-cd-on-call): how one team set up an on-call agent, as told by that team.
- [What are variables control charts? (NIST/SEMATECH handbook)](https://www.itl.nist.gov/div898/handbook/pmc/section3/pmc32.htm): the Western Electric rules and what they cost in false alarms.
- [Alerting on SLOs (Google SRE workbook)](https://sre.google/workbook/alerting-on-slos/): alerts built on an error budget, with the trade-offs of six designs.
- [ORCA-bench: How Ready Are Language Model Agents for Oncall? (Gong et al., 2026)](https://arxiv.org/abs/2607.28545): the large benchmark, including the effect of source code access.
