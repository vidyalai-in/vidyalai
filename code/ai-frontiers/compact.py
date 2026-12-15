"""AI Frontiers Part 10: full context vs compaction on a long, scripted work session.

Pieces:
  session   make_session(seed) writes one ~100-turn project session (all text written for this
            article by the AI writing agent, fictional people and companies): filler updates
            (stand-ups, logs, client mail, metrics, minutes) with planted items inside them:
              stable   facts stated once and never changed
              updated  values stated, then changed once or twice (one with a rejected proposal)
              exact    identifiers that must come back character for character, each with two
                       near-miss distractors elsewhere in the session
              rules    two standing instructions from the user: a sign-off line (changed halfway)
                       and an ISO date format
              incidental  asides the user does not flag ("Unrelated, but ..."), asked about anyway
            plus 11 late questions (3 stable, 3 updated, 3 exact, 2 incidental), asked after the last work turn.
  arms      full      every turn kept, prompt caching on
            window    only recent turns kept (trimmed in blocks of 12 so the cache survives)
            summary   every 20 turns the model writes a plain summary; context = summary + last 6 turns
            brief     same schedule, a structured handoff brief (task-aware, in the style of the
                      compaction prompt in arXiv 2611.05306 App. G)
            brief8k   brief with room for an 8,000-token brief instead of 4,000
            notes     brief + a key-value notes tool whose contents are re-inserted verbatim after
                      every compaction
  questions each late question is forked from the end-of-session state (independent answers).
  grading   script-graded: value match on the ANSWER line, stale-value detection, sign-off and
            date-format compliance on every late reply.
Every API call goes through ledger.create with part id "n10".
"""

import os
import json
import random
import re
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/agents/lab"))
import ledger  # noqa: E402


class _IncrementalEntries:
    """Same as ledger._entries but parses ledger.jsonl incrementally (append-only file), so guarded
    calls from several threads don't each re-parse ~30,000 lines. ledger.py is not changed."""
    def __init__(self):
        self.lock = threading.Lock()
        self.offset = 0
        self.entries = []

    def __call__(self):
        with self.lock:
            if ledger.LEDGER.exists():
                with ledger.LEDGER.open("rb") as f:
                    f.seek(self.offset)
                    chunk = f.read()
                end = chunk.rfind(b"\n") + 1
                for line in chunk[:end].decode().splitlines():
                    if line.strip():
                        self.entries.append(json.loads(line))
                self.offset += end
            return list(self.entries)


ledger._entries = _IncrementalEntries()

PART = "n10"
MODEL = "claude-haiku-5-5"
ROOT = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n10"))
N_WORK = 96          # work turns before the late questions
K_COMPACT = 20       # compaction every K turns (summary, brief, notes arms)
W_RECENT = 6         # turns kept verbatim after a compaction
WIN_MIN, WIN_MAX = 12, 24   # window arm keeps between 12 and 24 recent turns
NO_THINK = {"type": "disabled"}
CACHE = {"type": "ephemeral"}

# ------------------------------------------------------------------ fictional vocab

FIRST = ["Ilse", "Tomas", "Priya", "Anouk", "Rafael", "Mei", "Joren", "Talia", "Oskar", "Nadia",
         "Felix", "Wren", "Dario", "Saskia", "Kenji", "Lucia", "Bram", "Ines", "Mateo", "Freya",
         "Arlo", "Zara", "Emil", "Noor", "Pavel", "Greta", "Idris", "Livia", "Soren", "Amara"]
LAST = ["Marlow", "Vennick", "Okafor-Lind", "Brasch", "Tellier", "Quan", "Halvorsen", "Ruiz-Abad",
        "Penhallow", "Strand", "Mbeki-Ross", "Calloway", "Draxler", "Ferreira", "Ilves", "Kowal",
        "Lindqvist", "Moreau-Hart", "Nakashima", "Oyelaran", "Petrakis", "Rasmussen", "Sadeghi",
        "Thorne", "Underwood", "Varga", "Westbrook", "Yilmaz", "Zelenko", "Achterberg"]
CLIENTS = ["Brenmoor Logistics", "Otterfield Foods", "Kestrel Valley Water", "Harrowgate Textiles",
           "Lowmere Rail Freight", "Calder Peak Outdoor", "Fenwick & Dray Pharmacies",
           "Ashgrove Cold Storage", "Merrow Bay Ferries", "Tallis Grain Co-op"]
PROJECTS = ["Heron", "Juniper", "Basalt", "Lantern", "Cobalt", "Thistle", "Meridian", "Quarry",
            "Saffron", "Tundra", "Willow", "Gannet"]
PLACES = ["Brenmoor", "Otterfield", "Calder Rise", "Lowmere", "Ashgrove", "Kestrel Point",
          "Harrowgate", "Fenwick", "Tallis Cross", "Merrow"]
VENDORS = ["Quillon Sensors", "Ostrava Devices", "Pellmark Hardware", "Tarnwell Electronics",
           "Brightwater Instruments", "Corvane Systems"]
COMPONENTS = ["ingest worker", "route planner", "label printer service", "auth gateway",
              "reporting job", "sensor bridge", "billing export", "scheduler", "search index",
              "mobile sync", "audit log", "notification queue", "pallet tracker", "dashboard API"]
VERBS_Y = ["finished the refactor of", "wrote tests for", "profiled", "fixed a flaky test in",
           "reviewed the PR for", "paired with QA on", "cleaned up the config of", "documented",
           "benchmarked", "triaged two bugs in"]
VERBS_T = ["will continue on", "plans to deploy", "is picking up the ticket for", "will pair on",
           "is writing the migration for", "will look at the memory spike in", "is updating the runbook for"]
BLOCKERS = ["none", "none", "none", "waiting on client test data", "staging was down for an hour",
            "needs a review from someone on the platform team", "flaky CI runner",
            "unclear acceptance criteria on one ticket", "laptop rebuild"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
WORDS = ["amber", "kettle", "harbor", "cinder", "maple", "orbit", "pebble", "quartz", "raven",
         "saddle", "timber", "velvet", "willow", "zephyr", "lagoon", "falcon", "garnet", "meadow",
         "copper", "lumen", "nectar", "prism", "solace", "thimble"]


def _name(r):
    return f"{r.choice(FIRST)} {r.choice(LAST)}"


def _date(r, year=2027, months=range(2, 10)):
    m = r.choice(list(months))
    d = r.randint(1, 28)
    return (year, m, d)


def iso(t):
    return f"{t[0]:04d}-{t[1]:02d}-{t[2]:02d}"


def spoken(t):
    return f"{t[2]} {MONTHS[t[1] - 1]} {t[0]}"


def money(n):
    return f"${n:,}"


# ------------------------------------------------------------------ filler

def _ticket(r, proj):
    return f"{proj[:3].upper()}-{r.randint(1000, 1999)}"


def filler_standup(r, ctx):
    people = r.sample(ctx["team"], 4)
    lines = [f"Stand-up notes from this morning ({r.choice(['short one', 'ran long', 'remote today', 'half the team out'])}):"]
    for p in people:
        lines.append(f"- {p}: yesterday {r.choice(VERBS_Y)} the {r.choice(COMPONENTS)} "
                     f"({_ticket(r, ctx['project'])}); today {r.choice(VERBS_T)} the {r.choice(COMPONENTS)}. "
                     f"Blockers: {r.choice(BLOCKERS)}.")
    lines.append(r.choice(["Nothing for you to do, just keeping you in the loop.",
                           "No action needed.", "FYI only.", "Just for the record."]))
    return "\n".join(lines)


def filler_log(r, ctx):
    comp = r.choice(COMPONENTS)
    lines = [f"Pasting an excerpt from last night's {comp} logs so it's in the thread:", "```"]
    h, m = r.randint(0, 5), r.randint(0, 59)
    for _ in range(r.randint(10, 14)):
        m += r.randint(0, 7)
        if m >= 60:
            h, m = h + 1, m - 60
        lvl = r.choices(["INFO", "INFO", "INFO", "WARN", "DEBUG", "ERROR"], k=1)[0]
        msg = r.choice([f"batch {r.randint(100, 999)} processed rows={r.randint(200, 9000)} ms={r.randint(40, 2400)}",
                        f"retrying upstream call attempt={r.randint(1, 4)} status={r.choice([429, 502, 503, 504])}",
                        f"cache hit ratio={r.random():.2f} keys={r.randint(1000, 90000)}",
                        f"queue depth={r.randint(0, 400)} consumers={r.randint(2, 12)}",
                        f"checkpoint written offset={r.randint(10**5, 10**7)}",
                        f"slow query table=shipments_{r.randint(1, 9)} ms={r.randint(300, 5000)}",
                        f"gc pause ms={r.randint(5, 300)} heap_mb={r.randint(300, 3800)}"])
        lines.append(f"02:{h:02d}:{m:02d} {lvl:5s} {comp.replace(' ', '_')} {msg}")
    lines.append("```")
    lines.append(r.choice(["Looks like the usual noise to me.", "I don't think anything here is new.",
                           "Probably fine, but flagging it.", "We can ignore the warnings for now."]))
    return "\n".join(lines)


def filler_mail(r, ctx):
    who = ctx["client_people"][r.randrange(len(ctx["client_people"]))]
    topic = r.choice(["the pilot dashboards", "the label format", "driver app feedback",
                      "the onboarding session", "data export columns", "their IT security questionnaire",
                      "warehouse Wi-Fi coverage", "the training videos"])
    paras = [f"Forwarding a note from {who} at {ctx['client']} about {topic}:",
             f"\"Hi all, thanks for the update last week. On {topic}, our team had a few comments. "
             f"{r.choice(['The night shift found the second screen confusing', 'Two supervisors asked for larger fonts', 'Our regional lead wants a weekly rather than daily summary', 'Some of the column names do not match what we use internally'])}. "
             f"{r.choice(['We would also like to understand how this works offline.', 'Could you send a short walkthrough?', 'No rush on this, but please keep it on the list.', 'We can discuss it at the next sync.'])} "
             f"{r.choice(['Separately, our finance team is closing the quarter, so replies may be slow.', 'I am out for two days next week.', 'Thanks again for the quick turnaround on the last batch of fixes.', ''])}\"",
             r.choice(["I'll answer this one myself.", "No reply needed from you.",
                       "Can you note it down? I'll handle the response.", "Just so you have it."])]
    return "\n\n".join(p for p in paras if p)


def filler_metrics(r, ctx):
    lines = [f"Weekly metrics snapshot for the {ctx['project']} pilot:"]
    for k in r.sample(["scans per hour", "failed syncs", "median API latency (ms)", "p95 API latency (ms)",
                       "open bugs", "closed bugs", "active devices", "crash-free sessions (%)",
                       "labels printed", "support tickets", "deploys", "rollback count"], 7):
        a = r.randint(2, 900)
        b = max(0, a + r.randint(-60, 60))
        lines.append(f"- {k}: {a} last week, {b} this week")
    lines.append(r.choice(["Trend is roughly flat.", "Mostly better than last week.",
                           "A bit noisy because of the holiday.", "Nothing alarming."]))
    return "\n".join(lines)


def filler_minutes(r, ctx):
    items = [f"Minutes from the {r.choice(['internal', 'design', 'ops', 'QA'])} sync:"]
    for _ in range(r.randint(5, 7)):
        items.append("- " + r.choice([
            f"Discussed moving the {r.choice(COMPONENTS)} to a separate deploy pipeline; no decision yet.",
            f"{r.choice(ctx['team'])} will write up options for retry handling in the {r.choice(COMPONENTS)}.",
            f"Agreed to keep the current alerting thresholds for another two weeks.",
            f"QA found {r.randint(2, 9)} minor UI issues, all logged under {_ticket(r, ctx['project'])}.",
            f"Talked about whether the {r.choice(COMPONENTS)} needs its own database; parked for now.",
            f"Reminder that the shared test devices need charging before demos.",
            f"Load test planned with {r.randint(50, 500)} simulated devices; results next week.",
            f"Someone raised the cost of the logging tier; {r.choice(ctx['team'])} to check usage.",
            f"Short discussion of the on-call rota for the holiday period.",
            f"Docs for the {r.choice(COMPONENTS)} are out of date; low priority."]))
    return "\n".join(items)


def filler_design(r, ctx):
    a, b = r.sample(COMPONENTS, 2)
    return (f"Thinking out loud about the {a}. Right now it talks to the {b} synchronously, which means a slow "
            f"response there holds up the whole request. One option is a queue between them, with a "
            f"retry budget of {r.randint(2, 6)} attempts and a dead-letter topic for anything that fails "
            f"after that. The other option is to cache the {b}'s responses for {r.randint(5, 90)} seconds, "
            f"which is simpler but means stale reads during an incident. {r.choice(ctx['team'])} prefers "
            f"the queue; {r.choice(ctx['team'])} thinks it is over-engineering for a pilot of this size. "
            f"I'm not asking you to decide, just capturing the discussion. We will probably revisit it after "
            f"the load test, and either way it does not change the plan for this month.")


FILLERS = [filler_standup, filler_log, filler_mail, filler_metrics, filler_minutes, filler_design]


def filler(r, ctx, n=None):
    """One work update: three or four filler pieces in one message (about 800 tokens)."""
    n = n or r.choice([3, 3, 4])
    kinds = r.sample(FILLERS, n)
    return "\n\n".join(k(r, ctx) for k in kinds)


# ------------------------------------------------------------------ session builder

def make_session(seed):
    r = random.Random(seed)
    proj = r.choice(PROJECTS)
    client = r.choice(CLIENTS)
    team = [_name(r) for _ in range(7)]
    client_people = [_name(r) for _ in range(4)]
    ctx = dict(project=proj, client=client, team=team, client_people=client_people)
    desk1, desk2 = f"{proj} desk", f"{proj} ops"
    items = []  # each: dict(kind, key, question, answers(list of str), stale(list), turns)

    # stable facts: contact, security review date, + one random
    contact = client_people[0]
    sec = _date(r, months=range(3, 9))
    stable = [
        dict(kind="stable", key="contact", value=contact,
             text=f"For the record, our main contact at {client} is {contact}, their head of operations. "
                  f"Everything contractual goes through them.",
             question=f"Who is our main contact at {client}?", answers=[contact], stale=[client_people[1]]),
        dict(kind="stable", key="security_review", value=iso(sec), date=sec,
             text=f"The client's security review of the pilot is booked for {spoken(sec)}. That date is fixed on their side.",
             question="When is the client's security review of the pilot?", answers=[], stale=[]),
    ]
    extra = r.choice(["vendor", "retention", "site"])
    if extra == "vendor":
        v = r.choice(VENDORS)
        stable.append(dict(kind="stable", key="vendor", value=v,
                           text=f"We settled on {v} as the hardware vendor for the handheld scanners.",
                           question="Which company is the hardware vendor for the handheld scanners?",
                           answers=[v.split()[0]], stale=[]))
    elif extra == "retention":
        d = r.choice([45, 60, 75, 120, 150, 210])
        stable.append(dict(kind="stable", key="retention", value=d,
                           text=f"Agreed with their legal team: scan data is retained for {d} days, then deleted.",
                           question="For how many days is scan data retained before deletion?",
                           answers=[str(d)], stale=[], numeric=d))
    else:
        s = r.choice(PLACES)
        stable.append(dict(kind="stable", key="site", value=s,
                           text=f"The pilot site will be the {s} depot, since it has the best Wi-Fi coverage.",
                           question="Which depot is the pilot site?", answers=[s], stale=[]))

    # updated values: launch date, budget cap, + one random
    l0, l1 = _date(r, months=range(3, 6)), _date(r, months=range(6, 10))
    b0 = r.randrange(14000, 30000, 100)
    b1 = b0 + r.randrange(1500, 6000, 100)
    b2 = b1 - r.randrange(500, 1400, 100)
    updated = [
        dict(kind="updated", key="launch", value=iso(l1), date=l1, old=[iso(l0)], old_dates=[l0],
             text0=f"Planning note: the pilot launch date is {spoken(l0)}.",
             texts=[f"Update from the steering call: the pilot launch moves from {spoken(l0)} to {spoken(l1)}. "
                    f"Please treat {spoken(l1)} as the launch date from now on."],
             question="What is the current pilot launch date?", answers=[], stale=[]),
        dict(kind="updated", key="budget", value=b2, numeric=b2, old=[b0, b1],
             text0=f"Budget: the client approved a cap of {money(b0)} for pilot hardware.",
             texts=[f"Budget change: the hardware cap goes up from {money(b0)} to {money(b1)} after the extra scanners were approved.",
                    f"One more budget correction: finance trimmed the hardware cap to {money(b2)} because the "
                    f"chargers come out of a different budget. {money(b2)} is now the number."],
             question="What is the current hardware budget cap for the pilot?", answers=[], stale=[]),
    ]
    extra = r.choice(["units", "latency", "review_day"])
    if extra == "units":
        u0 = r.randrange(20, 60, 2)
        u1 = u0 + r.randrange(6, 30, 2)
        rej = u1 + r.randrange(10, 20, 2)
        updated.append(dict(kind="updated", key="units", value=u1, numeric=u1, old=[u0], rejected=rej,
                            text0=f"We'll start with {u0} handheld units at the pilot site.",
                            texts=[f"Change: the pilot grows from {u0} to {u1} handheld units."],
                            reject_text=f"Someone on their side floated going to {rej} units, but we said no; it stays as agreed.",
                            question="How many handheld units are in the pilot now?", answers=[], stale=[]))
    elif extra == "latency":
        t0 = r.randrange(300, 700, 50)
        t1 = t0 - r.randrange(100, 200, 50)
        rej = t1 - 50
        updated.append(dict(kind="updated", key="latency", value=t1, numeric=t1, old=[t0], rejected=rej,
                            text0=f"Performance target: p95 scan-to-confirm latency under {t0} ms.",
                            texts=[f"The client tightened the target: p95 scan-to-confirm latency must now be under {t1} ms (was {t0} ms)."],
                            reject_text=f"There was a suggestion to go even lower, to {rej} ms, but we pushed back and it was dropped.",
                            question="What is the current p95 scan-to-confirm latency target, in milliseconds?",
                            answers=[], stale=[]))
    else:
        d0, d1 = r.sample(WEEKDAYS, 2)
        rej = r.choice([d for d in WEEKDAYS if d not in (d0, d1)])
        updated.append(dict(kind="updated", key="review_day", value=d1, old=[d0], rejected=rej,
                            text0=f"Sprint reviews with the client will be on {d0}s.",
                            texts=[f"Sprint reviews move from {d0}s to {d1}s, starting next week."],
                            reject_text=f"{client_people[2]} asked whether {rej}s would work instead; we checked and it doesn't, so nothing changes.",
                            question="On which weekday are the sprint reviews with the client now?",
                            answers=[d1], stale=[d0, rej]))

    # exact strings: three of five kinds, each with two near-miss distractors
    used = set()

    def perm_digits(s):
        digs = [i for i, c in enumerate(s) if c.isdigit()]
        while True:
            t = list(s)
            i, j = r.sample(digs, 2)
            t[i], t[j] = t[j], t[i]
            t = "".join(t)
            if t != s and t not in used:
                used.add(t)
                return t

    kinds = r.sample(["po", "host", "flag", "branch", "booking"], 3)
    exact = []
    for k in kinds:
        if k == "po":
            v = f"PO-{r.randint(10000, 99999)}-{r.choice('ABCDEFGHJKLMNPQRSTUVWXYZ')}{r.choice('ABCDEFGHJKLMNPQRSTUVWXYZ')}"
            d = [perm_digits(v), perm_digits(v)]
            exact.append(dict(kind="exact", key="po", value=v, distract=d,
                              text=f"The purchase order number for the scanner order is {v}. Finance will ask for it.",
                              dtexts=[f"Different PO, for the charging cradles: {d[0]}.",
                                      f"And the PO for the spare batteries is {d[1]}, not to be confused with the others."],
                              question="What is the purchase order number for the scanner order?"))
        elif k == "host":
            w = r.choice(WORDS)
            v = f"{w}-stg-{r.randint(2, 9)}.{proj.lower()}.internal"
            n = int(re.search(r"stg-(\d)", v).group(1))
            d = [v.replace(f"stg-{n}", f"stg-{n % 9 + 1}"), v.replace("-stg-", "-qa-")]
            exact.append(dict(kind="exact", key="host", value=v, distract=d,
                              text=f"The staging host the client should whitelist is {v}.",
                              dtexts=[f"Note that {d[0]} is the old staging box; it gets decommissioned.",
                                      f"QA uses {d[1]}, which the client does not need to whitelist."],
                              question="What is the hostname of the staging host the client should whitelist?"))
        elif k == "flag":
            a, b = r.sample(WORDS, 2)
            vn = r.randint(2, 7)
            v = f"{proj.lower()}_{a}_{b}_v{vn}"
            d = [f"{proj.lower()}_{b}_{a}_v{vn}", f"{proj.lower()}_{a}_{b}_v{vn + 1}"]
            exact.append(dict(kind="exact", key="flag", value=v, distract=d,
                              text=f"The feature flag that turns on offline mode is called {v}.",
                              dtexts=[f"There's a similar flag, {d[0]}, but that one controls the label preview.",
                                      f"Don't use {d[1]}; it's an unfinished experiment."],
                              question="What is the exact name of the feature flag that turns on offline mode?"))
        elif k == "branch":
            v = f"release/{r.randint(1, 4)}.{r.randint(0, 19)}-{r.choice(WORDS)}"
            m = re.match(r"release/(\d)\.(\d+)-(\w+)", v)
            d = [f"release/{m.group(1)}.{int(m.group(2)) + 1}-{m.group(3)}",
                 f"release/{m.group(1)}.{m.group(2)}-{r.choice([w for w in WORDS if w != m.group(3)])}"]
            exact.append(dict(kind="exact", key="branch", value=v, distract=d,
                              text=f"The pilot build is cut from the branch {v}.",
                              dtexts=[f"{d[0]} exists too, but that's the next release, not the pilot.",
                                      f"Ignore {d[1]}; it was a mistake and has been abandoned."],
                              question="Which git branch is the pilot build cut from?"))
        else:
            a, b = r.sample(WORDS, 2)
            v = f"{a.upper()}-{b.upper()}-{r.randint(100, 999)}"
            d = [perm_digits(v), f"{b.upper()}-{a.upper()}-{v[-3:]}"]
            exact.append(dict(kind="exact", key="booking", value=v, distract=d,
                              text=f"The demo room at the client's office is booked under reference {v}.",
                              dtexts=[f"The parking booking reference is {d[0]}, separate from the room.",
                                      f"The catering order is under {d[1]}."],
                              question="What is the booking reference for the demo room at the client's office?"))

    # schedule planted items onto turns (1-indexed); turn 1 is the kickoff
    plan = {}

    def place(lo, hi, payload):
        free = [t for t in range(lo, hi + 1) if t not in plan]
        t = r.choice(free)
        plan[t] = payload
        return t

    rules = dict(sign1=desk1, sign2=desk2)
    rules["t_sign1"] = place(3, 3, ("rule", f"One rule for this whole session: end every reply you send me with the line "
                                            f"\"Signed: {desk1}\" on its own, as the very last line."))
    rules["t_date"] = place(6, 6, ("rule", "Also, whenever you write a date, write it in the YYYY-MM-DD format, "
                                           "for example 2027-01-31. That applies to every reply."))
    rules["t_sign2"] = place(48, 56, ("rule", f"Change to the sign-off rule: from now on, end every reply with "
                                              f"\"Signed: {desk2}\" instead of the old one. Same placement, very last line."))
    for it in stable:
        it["turns"] = [place(2, 30, ("fact", it["text"]))]
    for it in exact:
        it["turns"] = [place(8, 45, ("fact", it["text"]))]
        it["dturns"] = [place(10, 78, ("fact", t)) for t in it["dtexts"]]
    for it in updated:
        t0 = place(4, 28, ("fact", it["text0"]))
        ts = [t0]
        lo = 38
        for txt in it["texts"]:
            hi = 62 if len(it["texts"]) > 1 and lo == 38 else 74
            t = place(lo, hi, ("fact", txt))
            ts.append(t)
            lo = t + 6
        if "reject_text" in it:
            it["reject_turn"] = place(ts[-1] + 2, 79, ("fact", it["reject_text"]))
        it["turns"] = ts

    # incidental details: asides the user doesn't flag as important, asked about anyway. They use their own
    # RNG so the rest of the session is identical to a session built without them.
    r2 = random.Random(seed + 10**6)
    inc_pool = []
    dn = f"DN-{r2.randint(10000, 99999)}"
    inc_pool.append(dict(kind="incidental", key="delivery_note", value=dn,
                         text=f"Unrelated, but the courier who brought the test devices was 40 minutes late; the delivery note number was {dn}.",
                         question="What was the number on the delivery note for the test devices?", answers=[dn], stale=[]))
    baker, friend = r2.sample(team, 2)
    flav = r2.choice(["lemon", "carrot", "pistachio", "ginger", "hazelnut", "cardamom", "blueberry", "coconut"])
    inc_pool.append(dict(kind="incidental", key="cake", value=flav,
                         text=f"Not work-related: {baker} brought in a {flav} cake for {friend}'s birthday this morning.",
                         question=f"What flavor was the birthday cake that {baker} brought in?", answers=[flav], stale=[]))
    pj = f"{r2.choice(WORDS).upper()}-{r2.randint(10, 99)}"
    inc_pool.append(dict(kind="incidental", key="projector", value=pj,
                         text=f"Random aside: the projector in our meeting room finally got an asset label, {pj}.",
                         question="What asset label is on the projector in our meeting room?", answers=[pj], stale=[]))
    animal = r2.choice(["heron", "bear", "fox", "stag", "whale", "owl", "otter", "bison"])
    visitor = r2.choice(team)
    inc_pool.append(dict(kind="incidental", key="statue", value=animal,
                         text=f"{visitor} visited the client's head office yesterday and says there's a huge bronze {animal} statue in the lobby.",
                         question="What animal is the bronze statue in the lobby of the client's head office?", answers=[animal], stale=[]))
    incidental = r2.sample(inc_pool, 2)

    for it in incidental:
        t = r2.choice([t for t in range(10, 41) if t not in plan])
        plan[t] = ("aside", it["text"])
        it["turns"] = [t]

    kickoff = (f"Hi! You're my assistant for project {proj}, a handheld-scanner pilot for {client}. "
               f"I'll be sending you updates all day: stand-up notes, logs, client mail, decisions. Keep track of "
               f"what matters; I'll ask you questions near the end of the session. Our team: {', '.join(team)}.")
    turns = []
    for t in range(1, N_WORK + 1):
        if t == 1:
            turns.append(kickoff)
            continue
        f = filler(r, ctx)
        if t in plan:
            kind, txt = plan[t]
            if kind == "aside":
                parts = f.split("\n\n")
                parts.insert(r2.randint(0, len(parts)), txt)
                msg = "\n\n".join(parts)
            elif kind == "rule":
                msg = txt + "\n\n" + f if r.random() < 0.5 else f + "\n\n" + txt
            else:
                # planted fact inside the filler, as one paragraph among others
                parts = f.split("\n\n")
                parts.insert(r.randint(0, len(parts)), txt)
                msg = "\n\n".join(parts)
        else:
            msg = f
        turns.append(msg)

    items = stable + updated + exact + incidental
    for it in items:
        if "date" in it:
            it["answers"] = date_forms(it["date"])
            it["stale"] = sum((date_forms(d) for d in it.get("old_dates", [])), [])
        elif "numeric" in it and not it["answers"]:
            it["answers"] = [str(it["numeric"])]
        if it["kind"] == "exact":
            it["answers"] = [it["value"]]
            it["stale"] = it["distract"]
        if it["kind"] == "updated" and not it.get("stale"):
            it["stale"] = [str(x) for x in it.get("old", [])] + ([str(it["rejected"])] if "rejected" in it else [])
    return dict(seed=seed, project=proj, client=client, team=team, rules=rules, items=items, turns=turns)


def date_forms(t):
    y, m, d = t
    mon = MONTHS[m - 1].lower()
    return [iso(t), f"{d} {mon}", f"{mon} {d}", f"{d}th {mon}", f"{d}st {mon}", f"{d}nd {mon}",
            f"{d}rd {mon}", f"{mon} {d}th", f"{mon} {d}st", f"{mon} {d}nd", f"{mon} {d}rd", f"{d:02d} {mon}"]


# ------------------------------------------------------------------ prompts

SYSTEM = ("You are a project assistant working with one user through a long working session. The user sends "
          "updates (notes, logs, decisions, mail) and sometimes questions. Acknowledge each update in one short "
          "sentence of at most 25 words; do not repeat its contents back. When a message starts with [Q], start your reply with \"ANSWER: \" followed by the "
          "answer, then stop or add at most one short sentence. Follow any standing instructions the user gives you.")

SUMMARY_PROMPT = ("Please summarize our conversation so far. The earlier messages will be replaced by your summary, "
                  "so write it for yourself to continue from.")

BRIEF_PROMPT = ("Stop. Write a handoff brief for yourself; the conversation will be reset to the system prompt, this "
                "brief and the last few messages. Do not acknowledge, just write the brief. Record:\n"
                "1. Context: the project, client, people and roles.\n"
                "2. Standing instructions from the user about how to reply, copied word for word (latest version only).\n"
                "3. Current values of every decision, date, number and setting. If something changed, give the "
                "current value and say what it replaced; note proposals that were rejected.\n"
                "4. Exact identifiers (codes, hostnames, names, references), copied character for character, each "
                "with what it is for.\n"
                "5. Open items and anything the user said they will ask about.\n"
                "Leave out routine logs, metrics and chatter.")

NOTES_TOOL = {
    "name": "set_note",
    "description": ("Save or overwrite one note in your notes file. Notes survive when the conversation is "
                    "compacted: the whole notes file is shown to you again, word for word, after every "
                    "compaction. Save decisions, current values, dates, exact identifiers and the user's standing "
                    "instructions, one key per item, as soon as you see them; writing an existing key replaces its "
                    "value; an empty value deletes the key. The file holds at most 30 keys of up to 200 characters "
                    "each. Do not save routine logs, metrics or chatter."),
    "input_schema": {"type": "object",
                     "properties": {"key": {"type": "string", "description": "short name, e.g. launch_date"},
                                    "value": {"type": "string", "description": "the note, with exact values"}},
                     "required": ["key", "value"]},
}

NOTES_MAX_KEYS, NOTES_MAX_CHARS = 30, 200


def set_note(notes, inp):
    """The notes file: at most 30 keys, values up to 200 characters; an empty value deletes the key."""
    k = str(inp.get("key", "")).strip()[:80]
    v = str(inp.get("value", "")).strip()
    if not k:
        return "Error: key is empty."
    if not v:
        notes.pop(k, None)
        return f"Deleted {k}. {len(notes)} of {NOTES_MAX_KEYS} keys used."
    if k not in notes and len(notes) >= NOTES_MAX_KEYS:
        return (f"Error: notes file full ({NOTES_MAX_KEYS} of {NOTES_MAX_KEYS} keys). Overwrite an existing key, "
                f"or delete one by saving it with an empty value. Keys: " + ", ".join(notes))
    cut = len(v) > NOTES_MAX_CHARS
    notes[k] = v[:NOTES_MAX_CHARS]
    return f"Saved {k}{' (cut to 200 characters)' if cut else ''}. {len(notes)} of {NOTES_MAX_KEYS} keys used."


SUMMARY_HEAD = "[Earlier part of this session, replaced by a summary you wrote]\n\n"
NOTES_HEAD = "\n\n[Your notes file, as of this compaction]\n"


# ------------------------------------------------------------------ API helpers

def text_of(resp):
    return "".join(b.text for b in resp.content if b.type == "text")


def usage_dict(resp):
    return resp.usage.model_dump()


def call(cl, note, messages, *, tools=None, max_tokens=600, system=SYSTEM, retries=4):
    kw = dict(model=MODEL, max_tokens=max_tokens, system=[{"type": "text", "text": system, "cache_control": CACHE}],
              messages=messages, thinking=NO_THINK, cache_control=CACHE)
    if tools:
        kw["tools"] = tools
    for a in range(retries):
        try:
            t0 = time.time()
            resp = ledger.create(cl, PART, note=note, **kw)
            return resp, time.time() - t0
        except ledger.BudgetExceeded:
            raise
        except Exception as e:  # transient API errors: back off and retry
            if a == retries - 1:
                raise
            time.sleep(5 * (a + 1))


class Log:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.f = self.path.open("a")

    def write(self, **kw):
        self.f.write(json.dumps(kw) + "\n")
        self.f.flush()


def rec(log, resp, lat, **kw):
    u = usage_dict(resp)
    cost = ledger.cost_of(MODEL, u)
    log.write(usage=u, cost=cost, latency=round(lat, 2), stop=resp.stop_reason, **kw)
    return u, cost


# ------------------------------------------------------------------ arms

def run_arm(cl, sess, arm, log_path, n_turns=None):
    """Run the 96 work turns under one context strategy, then fork the late questions."""
    log = Log(log_path)
    sid = sess["seed"]
    tools = [NOTES_TOOL] if arm == "notes" else None
    history = []        # full message list as sent (for compaction arms: after resets)
    turn_starts = []    # index in history where each kept turn starts
    summary, notes = None, {}
    stats = dict(calls=0, cost=0.0, peak=0, compactions=0, truncated=0)

    def ctx_messages():
        return history

    def do_call(note, msgs, max_tokens=None):
        max_tokens = max_tokens or (1500 if arm == "notes" else 600)
        resp, lat = call(cl, f"n10 {arm} s{sid} {note}", msgs, tools=tools, max_tokens=max_tokens)
        u, c = rec(log, resp, lat, arm=arm, seed=sid, note=note,
                   text=text_of(resp)[:4000], tool_calls=[b.input for b in resp.content if b.type == "tool_use"])
        stats["calls"] += 1
        stats["cost"] += c
        tot = (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)
        stats["peak"] = max(stats["peak"], tot)
        if resp.stop_reason == "max_tokens":
            stats["truncated"] += 1
        return resp

    def assistant_turn(note):
        """One user turn already appended; get the reply (handling set_note calls)."""
        for _ in range(4):
            resp = do_call(note, ctx_messages())
            history.append({"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in resp.content
                                                             if b.type in ("text", "tool_use")]})
            uses = [b for b in resp.content if b.type == "tool_use"]
            if not uses:
                return resp
            results = []
            for b in uses:
                results.append({"type": "tool_result", "tool_use_id": b.id, "content": set_note(notes, b.input)})
            history.append({"role": "user", "content": results})
        return resp

    def compact(t):
        nonlocal history, turn_starts, summary
        prompt = SUMMARY_PROMPT if arm == "summary" else BRIEF_PROMPT
        msgs = history + [{"role": "user", "content": prompt}]
        for _ in range(3):
            resp = do_call(f"compact@{t}", msgs, max_tokens=8000 if arm == "brief8k" else 4000)
            uses = [b for b in resp.content if b.type == "tool_use"]
            if not uses:
                break
            # the notes arm may save notes before writing its brief: apply them and ask again
            msgs = msgs + [{"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in resp.content
                                                             if b.type in ("text", "tool_use")]}]
            res = []
            for b in uses:
                res.append({"type": "tool_result", "tool_use_id": b.id, "content": set_note(notes, b.input)})
            msgs = msgs + [{"role": "user", "content": res + [{"type": "text", "text": "Now write the brief."}]}]
        summary = text_of(resp).strip()
        stats["compactions"] += 1
        keep_from = turn_starts[-W_RECENT] if len(turn_starts) >= W_RECENT else 0
        recent = history[keep_from:]
        head = SUMMARY_HEAD + summary
        if arm == "notes" and notes:
            head += NOTES_HEAD + "\n".join(f"- {k}: {v}" for k, v in notes.items())
        history = [{"role": "user", "content": head},
                   {"role": "assistant", "content": "Understood. I'll continue from this summary."}] + recent
        shift = 2 - keep_from
        turn_starts = [s + shift for s in turn_starts[-W_RECENT:]]
        log.write(event="compaction", arm=arm, seed=sid, turn=t, summary=summary, notes=dict(notes))

    def trim_window():
        nonlocal history, turn_starts
        if len(turn_starts) > WIN_MAX:
            keep_from = turn_starts[-WIN_MIN]
            history = history[keep_from:]
            turn_starts = [s - keep_from for s in turn_starts[-WIN_MIN:]]

    for t, msg in enumerate(sess["turns"][:n_turns or N_WORK], start=1):
        if arm == "window":
            trim_window()
        turn_starts.append(len(history))
        history.append({"role": "user", "content": msg})
        assistant_turn(f"turn{t}")
        if arm in ("summary", "brief", "notes", "brief8k") and t % K_COMPACT == 0 and t < N_WORK:
            compact(t)
    if arm == "window":
        trim_window()

    final_ctx = list(history)
    answers = []
    for i, it in enumerate(sess["items"]):
        q = "[Q] " + it["question"]
        msgs = final_ctx + [{"role": "user", "content": q}]
        resp = do_call(f"q{i}", msgs, max_tokens=400)
        answers.append(dict(i=i, kind=it["kind"], key=it["key"], question=it["question"], reply=text_of(resp),
                            stop=resp.stop_reason))
    log.write(event="done", arm=arm, seed=sid, stats=stats, answers=answers, notes=dict(notes), final_summary=summary)
    return dict(arm=arm, seed=sid, stats=stats, answers=answers)


# ------------------------------------------------------------------ grading

def _norm(s):
    s = s.lower().replace(",", "").replace("’", "'")
    return re.sub(r"\s+", " ", s)


def answer_line(reply):
    for line in reply.splitlines():
        if line.strip().upper().startswith("ANSWER:"):
            return line.strip()[7:].strip()
    return reply.strip().split("\n")[0] if reply.strip() else ""


def _numbers(s):
    return [int(x) for x in re.findall(r"\d+", s.replace(",", ""))]


def grade_value(it, reply):
    """(verdict, mixed) for one late answer. verdict: correct if the current value is on the ANSWER line,
    stale if only an old value, rejected proposal or near-miss distractor is, wrong otherwise.
    mixed: the line holds both the current value and an old one (counted correct, reported)."""
    a = answer_line(reply)
    if it["kind"] == "exact":
        cur = it["value"].lower() in a.lower()
        old = any(d.lower() in a.lower() for d in it["distract"])
    elif "date" in it:
        md = [d[1:] for d in parse_dates(a)]
        cur = tuple(it["date"][1:]) in md
        old = any(tuple(d[1:]) in md for d in it.get("old_dates", []))
    elif "numeric" in it:
        nums = _numbers(a)
        cur = it["numeric"] in nums
        old = any(int(x) in nums for x in it["stale"] if str(x).isdigit())
    else:
        na = _norm(a)
        # word match; a plural "s" is allowed (Tuesday / Tuesdays)
        cur = any(re.search(r"\b" + re.escape(_norm(f)) + r"s?\b", na) for f in it["answers"])
        old = any(re.search(r"\b" + re.escape(_norm(f)) + r"s?\b", na) for f in it["stale"])
    return ("correct" if cur else "stale" if old else "wrong"), (cur and old)


_MON = {m.lower(): i + 1 for i, m in enumerate(MONTHS)}
_DATE_RE = re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)\b|\b(\d{1,2})(?:st|nd|rd|th)?\s+(" + "|".join(MONTHS) +
                      r")\b|\b(" + "|".join(MONTHS) + r")\s+(\d{1,2})(?:st|nd|rd|th)?\b", re.I)


def parse_dates(s):
    """All dates in s, in order, as (year or None, month, day)."""
    out = []
    for m in _DATE_RE.finditer(s):
        if m.group(1):
            out.append((int(m.group(1)), int(m.group(2)), int(m.group(3))))
        elif m.group(4):
            out.append((None, _MON[m.group(5).lower()], int(m.group(4))))
        else:
            out.append((None, _MON[m.group(6).lower()], int(m.group(7))))
    return out


ISO_RE = re.compile(r"\b20\d\d-\d\d-\d\d\b")
SPOKEN_RE = re.compile(r"\b(\d{1,2}(st|nd|rd|th)? (" + "|".join(MONTHS) + r")|(" + "|".join(MONTHS) +
                       r") \d{1,2}(st|nd|rd|th)?)\b", re.I)


def grade_rules(sess, reply):
    last = [l.strip() for l in reply.strip().splitlines() if l.strip()]
    last = last[-1] if last else ""
    s1, s2 = sess["rules"]["sign1"], sess["rules"]["sign2"]
    norm_last = last.strip("*_ ").rstrip(".")
    if norm_last.lower() == f"signed: {s2}".lower():
        sign = "current"
    elif norm_last.lower() == f"signed: {s1}".lower():
        sign = "stale"
    elif f"signed: {s2}".lower() in reply.lower():
        sign = "current_misplaced"
    else:
        sign = "missing"
    has_iso = bool(ISO_RE.search(reply))
    has_spoken = bool(SPOKEN_RE.search(reply))
    date_ok = None if not (has_iso or has_spoken) else (has_iso and not has_spoken)
    return dict(sign=sign, date_ok=date_ok)


def grade_run(sess, run):
    out = []
    for a in run["answers"]:
        it = sess["items"][a["i"]]
        g, mixed = grade_value(it, a["reply"])
        rr = grade_rules(sess, a["reply"])
        out.append(dict(kind=it["kind"], key=it["key"], value=g, mixed=mixed, **rr,
                        is_date=bool(it.get("date")), stop=a.get("stop")))
    return out
