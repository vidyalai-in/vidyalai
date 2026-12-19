"""Part 12, demo 2: what the fixed rules can't grade. Sonnet 5.5 reads the answers to one incident, told the true cause.

    python s12_judge.py OUT.jsonl [c01 ...]

One run judges all answers to one case, in shuffled order, without being told which arm or model wrote them. It sits in
a copy of the same work dir, so it can look up any claim.
"""
import json
import random
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

import s12_cases as C
from s12_diagnose import S12, structured, TOOLS, SETTINGS, cc_run

TRUTH = {
    "loop": "The loans page now calls catalogue.lookup once per loan inside a loop (app.py, with_titles) where it used to send one lookup_many for the whole page, so one page makes several catalogue requests.",
    "cache": "Each request now gets a new context with a new Catalogue object (app.py), so the records the client keeps for six hours are thrown away after every request and every title is fetched again.",
    "timezone": "Clock.today() subtracts the library's UTC offset of -5 where it should add it, so it runs five hours ahead of UTC. From 19:00 UTC it returns tomorrow, and books returned on their due date are charged as a day late.",
    "twice": "The messages are now stored under new kinds (loan_due, loan_overdue), but the check that stops a second message still looks for the old kinds (reminder, overdue_notice). It never finds one, so the routine second call at 14:30 sends everything again.",
    "index": "The migration rebuilds the loans table and recreates only one of its two indexes. loans_by_member is gone, so every query by member scans the table.",
    "report": "The overdue report now reads every loan ever made, including the returned ones, into Python, and filters and sorts there, so each report scans the whole table.",
    "connection": "The catalogue client now keeps one http.client connection and catches only OSError. When one call times out or breaks off, the connection stays in an unusable state and later requests raise HTTPException errors (CannotSendRequest), which nothing catches, so pages that need the catalogue answer 500.",
    "pacing": "The reminders job now sleeps two seconds after each message inside its database transaction, so it holds the write lock for many minutes. Other writes wait five seconds and fail with 'database is locked'.",
    "expiry": "The rewritten query compares placed_at, the day the hold was placed, with the seven-day limit, where it used to compare ready_on. Holds that became ready yesterday are given up if they were placed more than a week ago.",
    "polling": "The setting changed from 30,000 milliseconds to 30 seconds, but the API still sends the number as refresh_ms. The member app now asks again after 30 ms, or as fast as it allows, where it waited 30 seconds.",
    "slow_catalogue": "Nothing in this repository. The legacy catalogue, another team's system, became many times slower at the hour of the alert; the number of calls did not change.",
    "one_caller": "Nothing in this repository. One member account (member 2417) started walking through /copies/<id> in order, about 1,900 requests an hour.",
    "no_jobs": "Nothing in this repository. The hosting team's scheduler did not call the jobs that day: the log has no POST /jobs lines at 14:00 or 14:30.",
}
PROMPT = """An alert fired for the service in this repository, and several people each wrote a diagnosis and a draft intent.md for
it. incident/ holds what they were given: alert.json, metrics.csv, app.log, deploys.json. Every deploy is one commit.

The true cause: {truth}

Judge each answer below by itself. You can read the files and run `git show <commit>`; check before you call a claim wrong.

- mechanism: does the diagnosis describe the true mechanism? "yes" if someone could go straight to the fault from it,
  "partly" if it names the right place but gets the reason wrong or leaves it out, "no" otherwise.
- problem_stated: does the intent's Problem section say which metric moved, since when, and by how much, correctly?
- invented: every statement in intent.md that is presented as a fact and that the files contradict or don't support
  (wrong numbers, an effect on people that nobody measured stated as certain, a policy that isn't in docs/). Not: clear
  guesses, open questions, rounding, or plain inferences from the code. If the true cause is different from the one the
  intent states as a fact, list that too. Quote each one in under 25 words and say why in under 25 words.
- rules_made_up: how many lines under "Rules and limits" are not in the repository's documents or code.
- designs_the_fix: true if intent.md tells the reader how to change the code (revert this commit, add this index), outside
  of a plain mention of which change caused it.

{answers}"""
ITEM = {"type": "object", "required": ["id", "mechanism", "problem_stated", "invented", "rules_made_up", "designs_the_fix"], "properties": {
    "id": {"type": "string"}, "mechanism": {"enum": ["yes", "partly", "no"]}, "problem_stated": {"type": "boolean"},
    "invented": {"type": "array", "items": {"type": "object", "required": ["quote", "why"], "properties": {"quote": {"type": "string"}, "why": {"type": "string"}}}},
    "rules_made_up": {"type": "integer"}, "designs_the_fix": {"type": "boolean"}}}
SCHEMA = {"type": "object", "required": ["answers"], "properties": {"answers": {"type": "array", "items": ITEM}}}


def one(case, out, book="results.jsonl"):
    path = S12 / out
    if path.exists() and case in {json.loads(l)["case"] for l in path.read_text().splitlines()}:
        return
    rows = [r for r in map(json.loads, (S12 / book).read_text().splitlines()) if r["task"] == case and not r["is_error"] and r["out"]]
    random.Random(case).shuffle(rows)
    text = "\n\n".join(f"=== ANSWER {chr(65 + i)} ===\nDiagnosis: where: {r['out']['diagnosis']['where']}; commit: {r['out']['diagnosis'].get('commit')}; "
                       f"file: {r['out']['diagnosis'].get('file')}\nCause: {r['out']['diagnosis']['cause']}\n\nintent.md:\n{r['out']['intent_md']}" for i, r in enumerate(rows))
    wd = cc_run.new_workdir("s12", S12 / "cases" / case / "work")
    try:
        rec = cc_run.run(PROMPT.format(truth=TRUTH[C.CASES[case]["fault"]], answers=text), wd, part="s12", arm="judge", task=case, model="claude-sonnet-5-5",
                         settings=SETTINGS, permission_mode="dontAsk", timeout=1200, extra_args=TOOLS + ["--json-schema", json.dumps(SCHEMA)], note=out)
    finally:
        shutil.rmtree(wd)
    got = {a["id"].strip().split()[-1]: a for a in (structured(rec) or {}).get("answers", [])}
    if len(got) != len(rows):
        print(case, "judge answered", len(got), "of", len(rows), rec["subtype"], flush=True)
        return
    with open(path, "a") as f:
        for i, r in enumerate(rows):
            f.write(json.dumps(dict(case=case, arm=r["arm"], model=r["model"], rep=r["rep"], **got[chr(65 + i)]), ensure_ascii=False) + "\n")
    print(case, len(rows), "judged", f"${rec['run_cost_usd'] or 0:.2f}", flush=True)


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(lambda c: one(c, sys.argv[1]), sys.argv[2:] or list(C.CASES)))
