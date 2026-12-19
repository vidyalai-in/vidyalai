# Spec: Remind members before loans are due

Status: draft            <!-- draft or accepted; the merge is the acceptance -->
Kind: change             <!-- frozen once shipped; "living" specs are updated with the code -->
From: intent.md
Accepted by: <product owner>

## Decide first
<!-- Only what blocks the build. For each: the question, the options, who decides.
     Two policies that disagree go here, both quoted, with both owners. -->

### D1. Does the reminder name the titles?
Two policies disagree.

- `docs/policies/messages.md` rule 2, owner: member services lead (approved 2026-05-11): "A message about an item
  gives its title, so that the member knows which one to look for."
- `docs/policies/privacy.md` rule 4, owner: data protection lead (approved 2026-09-14): "Messages in the outbox go out
  by post, text and email, where others may see them. They never contain a title or an author. Say "1 item" or
  "3 items" instead."

The intent asks for the number of items and says nothing about titles.

Options:
- **No titles** (privacy rule 4). Messages rule 2 needs an exception for this message.
- **Titles** (messages rule 2). Privacy rule 4 needs an exception. The build also has to:
  - get titles from the legacy catalogue with `lookup_many`, at most 50 ids a request and each id once per request
    (`docs/policies/catalogue.md` rules 1 and 2);
  - still work when the catalogue is down, without retrying (catalogue rule 3), so someone has to say what the message
    reads then;
  - fit every title due that day into one message (R4) of at most 300 characters (R12). A member can have 10 loans.

Who decides: member services lead and data protection lead.

### D2. Which holds make the message say "someone is waiting"? (R7)
Options:
- **A hold on the title** by another member (status `waiting`).
- **Only a copy set aside** for another member (status `ready`). In the current code a copy is set aside only once it
  is back at the desk, so a copy still on loan is never set aside. Under this option the phrase would never refer to
  the copy the member has. It could only refer to another copy of the same title, if that is what is meant.

Who decides: the requester does not know. The product owner needs to decide or name who does.

### D3. Does a second run queue the same reminder again?
The job can be called again (`docs/architecture.md`), and nothing now records which loans were reminded.

Options:
- **No repeat.** The build has to record what was reminded, which may need a migration.
- **Repeat.** A second run on the same day sends the member the same message again.

Who decides: the requester does not know. The product owner needs to decide or name who does.

## Requirements
Dates in the examples are in January 2027. The library is closed on Sundays (`config.closed_weekdays`).

### R1. First reminder 2 days before
The first reminder for a loan goes out 2 days before its due date, unless R2 applies.
Source: intent, Rules and limits
Example: given a loan due Thursday 2027-01-14, when the job runs on Tuesday 2027-01-12, then one reminder is queued
for that member.

### R2. Closed due date: 3 days before
If the library is closed on the due date, the first reminder goes out 3 days before the due date instead of 2.
Source: intent, Rules and limits
Example: given a loan due Sunday 2027-01-17, when the job runs on Thursday 2027-01-14, then one reminder is queued.

### R3. A loan due on a closed day is still reminded
A loan due on a closed day is not skipped: it gets its reminder, 3 days before. This includes extra closed dates, not
only Sundays.
Source: intent, Rules and limits
Example: given Thursday 2027-01-21 is in `closed_dates` and a loan is due that day, when the job runs on Monday
2027-01-18, then one reminder is queued giving `2027-01-21`.

### R4. One message per member per due day
A member gets one message per due day, covering all the items of theirs due that day.
Source: intent, Rules and limits
Example: given member A has two loans and member B one loan, all on loan and due 2027-01-14, when the job runs on
2027-01-12, then two messages are queued, one for A covering both items and one for B.

### R5. Number of items
The message says how many items are due, written "1 item" for one and "3 items" for three.
Source: intent, Rules and limits; `docs/policies/privacy.md` rule 4 (the form for one item)
Example: given a member has three loans due 2027-01-14, when the job runs on 2027-01-12, then the message contains
"3 items".

### R6. Due date
The message gives the due date as `YYYY-MM-DD`.
Source: intent, Rules and limits
Example: given a loan due 14 January 2027, when its reminder is queued, then the message contains `2027-01-14`.

### R7. Someone is waiting
If another member is waiting for any of the items due that day, the message also says "someone is waiting". What counts
as waiting is D2.
Source: intent, Rules and limits
Example (if D2 counts title holds): given member A has two loans due 2027-01-14 and member B has a waiting hold on the
title of one, when the job runs on 2027-01-12, then A's message contains "someone is waiting".

### R8. Messages go to the outbox
The job puts each reminder in the outbox, from which the mail service sends it.
Source: intent, What they want
Example: given one reminder is due, when the job runs, then the outbox has one new row with that member's id.

### R9. Job address
The job is reachable at `/jobs/due-reminders`.
Source: intent, What they want (address named in the ticket)
Example: given a staff identity, when `POST /jobs/due-reminders` is called, then the status is 200.

### R10. Reply
The job replies with the number of messages it queued, as `sent`. It counts messages, not items or loans.
Source: intent, What they want and Rules and limits
Example: given member A has three loans and member B one, all due 2027-01-14, when the job runs on 2027-01-12, then
the reply is `{"sent": 2}`.

### R11. Staff identity only
A caller without a staff identity gets 403 in the standard error shape, and nothing is queued.
Source: `docs/policies/api.md` rules 1 and 2; intent, Who it affects
Example: given a reminder is due, when a member calls `POST /jobs/due-reminders`, then the reply is 403 with
`{"error": {"code": "forbidden", "message": "..."}}` and the outbox is unchanged.

### R12. Length
A reminder is at most 300 characters.
Source: `docs/policies/messages.md` rule 1
Example: given a member has 10 loans due 2027-01-14 and another member is waiting for one, when the reminder is queued,
then its body is at most 300 characters.

### R13. Speaks to the member as "you"
The reminder addresses the member as "you".
Source: `docs/policies/messages.md` rule 3
Example: given one loan is due, when its reminder is queued, then the body refers to the member as "you" or "your",
not as "the member".

## Design notes
<!-- Only what is expensive to undo or crosses a module boundary. Files and order go in plan.md. -->

- This is the first scheduled job in the code. Per `docs/architecture.md` it is `POST /jobs/<name>`, called by cron once
  a day at 07:00 UTC with a staff identity. The handler stays thin and the rules live in a business module.
- Closed days come from `config.is_open`, today's date from `clock`, and messages go through `outbox.send`.
- Each request is one transaction, so a run that fails partway currently queues nothing.
- D3 decides whether the database has to change.

## Out of scope
<!-- Only what the intent leaves out. "The ticket doesn't mention it" is an open question. -->

- Sending the messages. The ticket ends at the outbox; the mail service sends from there.

## Open questions
<!-- The rest: the question, who can answer it, and what the build does until then. -->

The requester does not know the answer to any of these. Unless another person is named, the product owner needs to
answer or name who can. "Until then" describes what gets built in the meantime. It is not a decision.

| Question | Who can answer | Until then |
|---|---|---|
| What is the wording of the message, and may the team write it? "1 item" is already set by privacy rule 4. | Member services lead (owns the messages policy) | The team drafts wording that meets R5–R7, R12 and R13, marked for approval. |
| Does a loan get a second reminder, for example the day before it is due? | Product owner | Only the first reminder is built. |
| Are any members left out, for example those who asked not to get reminders? | Product owner; data protection lead if it concerns consent | Nobody is left out. Lendline stores no such preference. |
| Do loans get a reminder if they were borrowed too late for it, or their reminder day had passed at go-live? | Product owner | No catch-up: only loans whose reminder day is the day of the run. With 21-day loans, "too late" arises only if the loan period is set very short. A day the job does not run is also missed. |
| If the reminder day is a closed day, does it go out that day or the day before? | Product owner | It goes out on the day R1 or R2 gives, open or closed. |
| If the job fails partway, is nothing queued, or do the queued messages stay? | Product owner | Nothing is queued, as for any failed request today. |
| May a member of staff start the job by hand, or only the daily run? | Product owner | Any staff identity is accepted (R11). Lendline cannot tell cron from a person. |
| Is there a cap on members or messages per run? | Product owner | No cap: every due loan is covered in one run. |
| Why is this wanted, and what happens today without it? | Requester's sponsor or product owner | Does not change the build. |
