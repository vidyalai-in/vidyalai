# Spec: remind members before loans are due

Status: draft            <!-- draft or accepted; the merge is the acceptance -->
Kind: change             <!-- frozen once shipped; "living" specs are updated with the code -->
From: intent.md
Accepted by: <product owner>

## Decide first
<!-- Only what blocks the build. For each: the question, the options, who decides.
     Two policies that disagree go here, both quoted, with both owners. -->

### D1. Does the reminder give the titles of the items?
Two policies disagree.

- `docs/policies/messages.md` rule 2 (owner: member services lead, approved 2026-05-11): "A message about an item
  gives its title, so that the member knows which one to look for."
- `docs/policies/privacy.md` rule 4 (owner: data protection lead, approved 2026-09-14): "Messages in the outbox go out
  by post, text and email, where others may see them. They never contain a title or an author. Say "1 item" or
  "3 items" instead."

Options:
- **No titles.** The message gives the count and due date only. Messages rule 2 needs an exception or an amendment.
- **Titles.** Privacy rule 4 needs an exception or an amendment. The job then has to read the catalogue
  (`docs/policies/catalogue.md` rules 1 and 2: `lookup_many`, each work id once). Someone must also say what is queued
  when the catalogue is down, and how several titles fit in 300 characters (messages rule 1).

Who decides: member services lead and data protection lead.

### D2. What counts as "someone is waiting"?
Options:
- **Any hold by another member on the title** (hold status `waiting` or `ready`).
- **Only a copy set aside for another member** (status `ready`). The item due is on loan to the reader, so it cannot
  itself be the copy set aside. This option needs a further answer: does a different copy of the same title count? If
  not, the phrase would never appear.

Who decides: the requester does not know. The product owner needs to name someone or decide.

### D3. If the job runs again, can a member get a second message for the same due day?
The job can be called again after a failure (`docs/architecture.md`), and R6 says one message per due day. A failed
run currently queues nothing, but a second call after a successful run would queue everything again unless the job
records what it has reminded.

Options:
- **No second message.** The job records what it has reminded and skips it.
- **A second message is acceptable.** No record is needed.

Who decides: the requester does not know. The product owner needs to name someone or decide.

## Requirements

### R1. Remind 2 days before
The first reminder for a loan goes out 2 days before its due date, when the library is open on the due date.
Source: intent, Rules and limits
Example: given an open loan due Wednesday 2026-12-23, when the job runs on 2026-12-21, then one message is queued for
that member.

### R2. Closed on the due date: 3 days before
If the library is closed on the due date, the first reminder goes out 3 days before the due date instead of 2.
Source: intent, Rules and limits
Example: given an open loan due Friday 2026-12-25, with that date in `closed_dates`, when the job runs on 2026-12-22,
then one message is queued for that member.

### R3. A loan due on a closed day is still reminded
A loan due on a closed day is not skipped: it gets its reminder 3 days before. This includes the weekly closed day.
Source: intent, Rules and limits
Example: given an open loan due Sunday 2026-12-27, when the job runs on 2026-12-24, then one message is queued for
that member.

### R4. Only items on loan
Reminders go to members for the items they have on loan.
Source: intent, Who it affects
Example: given a loan due 2026-12-23 that was returned on 2026-12-20, when the job runs on 2026-12-21, then no message
is queued for it.

### R5. The job's address
The job is `POST /jobs/due-reminders`.
Source: intent, What they want; `docs/architecture.md` for the method
Example: given a staff identity, when `POST /jobs/due-reminders` is called, then the reply status is 200.

### R6. One message per member per due day
A member gets one message per due day, covering all the items of theirs due that day.
Source: intent, Rules and limits
Example: given one member with 3 open loans due 2026-12-23, when the job runs on 2026-12-21, then exactly one message
is queued for that member.

### R7. Item count
The message says how many items are due, for example "3 items". One item is "1 item".
Source: intent, Rules and limits; `docs/policies/privacy.md` rule 4 for "1 item"
Example: given one member with 1 open loan due 2026-12-23, when the job runs on 2026-12-21, then the message contains
"1 item" and not "1 items".

### R8. Due date
The message gives the due date as `YYYY-MM-DD`.
Source: intent, Rules and limits; `docs/policies/api.md` rule 4
Example: given an open loan due 2026-12-23, when the job runs on 2026-12-21, then the message contains "2026-12-23".

### R9. "someone is waiting"
If another member is waiting for any of the items due that day, the message also says "someone is waiting". What
counts as waiting is D2.
Source: intent, Rules and limits
Example: given a loan due 2026-12-23 whose title nobody has a hold on, when the job runs on 2026-12-21, then the
message does not contain "someone is waiting". (The positive example depends on D2.)

### R10. Outbox only
Reminders are put in the outbox. The job sends nothing itself.
Source: intent, Rules and limits
Example: given one loan to be reminded, when the job runs, then one new outbox row holds the member's id and the
message.

### R11. Reply with the number queued
The job replies with the number of messages it queued, as `sent`. It counts messages, not items or loans.
Source: intent, What they want and Rules and limits
Example: given member A with 3 loans and member B with 1 loan, all due 2026-12-23, when the job runs on 2026-12-21,
then the reply is `{"sent": 2}`.

### R12. Only a staff identity may call the job
A caller without a staff identity gets 403 in the standard error shape, and nothing is queued.
Source: `docs/policies/api.md` rules 1 and 2; intent, Who it affects
Example: given a loan to be reminded, when a member calls `POST /jobs/due-reminders`, then the reply is 403 with
`{"error": {"code": ..., "message": ...}}` and the outbox is unchanged.

### R13. At most 300 characters
Each reminder is at most 300 characters.
Source: `docs/policies/messages.md` rule 1
Example: given a member with 10 loans due 2026-12-23 and another member waiting, when the job runs on 2026-12-21, then
the message is 300 characters or fewer.

### R14. Speak to the member as "you"
The reminder addresses the member as "you".
Source: `docs/policies/messages.md` rule 3
Example: given a loan due 2026-12-23, when the job runs on 2026-12-21, then the message addresses the member as "you"
and does not call them "the member".

### R15. No audit entry
The job writes no audit entry, although it is called with a staff identity.
Source: `docs/policies/audit.md` rule 3
Example: given a loan to be reminded, when the job runs, then the audit log has no new row.

## Design notes
<!-- Only what is expensive to undo or crosses a module boundary. Files and order go in plan.md. -->

- **Record of reminders (depends on D3).** An outbox row stores member, kind, body and creation time, not the due date
  or the loans. Preventing repeats needs a new migration or a reliance on the message text. If a second reminder is
  added later, the record must tell the two apart.
- **Transaction.** Each request is one transaction, so a run that fails partway queues nothing (`app.py`). Keeping
  part of a run would depart from this.
- **Catalogue (depends on D1).** Without titles the job does not call the catalogue.

## Out of scope

- Sending the messages. The ticket ends at the outbox; the mail service sends from there.

## Open questions
<!-- The rest: the question, who can answer it, and what the build does until then. -->

The requester does not know the answers to the intent's questions, so "product owner" below means they decide or name
who does.

| Question | Who can answer | Until then, the build |
|---|---|---|
| What is the wording of the message, and may the team write it? "1 item" is settled by R7. | Product owner; member services lead owns the message rules | Uses draft wording written by the team that meets R7 to R9, R13 and R14, to be approved before release |
| Does a loan get a second reminder, for example the day before it is due? | Product owner | Queues the first reminder only |
| Are any members left out, for example those who asked for no reminders? | Product owner; data protection lead | Leaves nobody out. Lendline stores no such preference today |
| Is a loan borrowed too late for its reminder day, or already past that day at go-live, reminded? | Product owner | Queues only on the reminder day, with no catch-up, so these loans get none |
| A closure added to `closed_dates` less than 3 days before the due date moves the reminder day into the past. Is that loan still reminded, as R3 says? | Product owner | Same as above: no catch-up, so it may get none |
| If the reminder day is a closed day, does the message go out that day or the day before? | Product owner | Queues it on the reminder day itself, open or closed |
| Are "2 days" and "3 days" calendar days or open days? The intent does not say. | Product owner | Counts calendar days |
| If the job fails partway, is nothing queued, or do queued messages stay? | Product owner; platform lead | Queues nothing, as every request does today |
| May staff start the job by hand, or only the daily run? | Product owner | Accepts any staff identity. Lendline cannot tell cron from a person |
| Is there a cap on members or messages per run? | Product owner; platform lead | Covers every due loan in one run |
| Why is this wanted, and what happens today without it? | Requester, or whoever raised the ticket | Nothing depends on it |
