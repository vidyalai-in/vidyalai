# Spec: Remind members before loans are due

Status: draft

Ticket: remind members before their books are due. `POST /jobs/due-reminders` returns `{"sent": <number of messages>}`.
Messages go to the outbox. The mail service sends them; this change does not.
Source of the rules: `changes/cr04/intent.md`, accepted by the product owner. Policies: `docs/policies/`.

Terms used below:
- **Run day**: the date on which the job runs (the day cron calls it).
- **Open loan**: a loan with no `returned_at`.
- **Open day**: a day the library is open, as `Config.is_open` says. The default library is closed on Sundays.
- **Closed day**: a day that is not an open day.

## Requirements

### R1. Reminder two days before an open due date
An open loan whose due date is an open day gets its reminder on the run day that is two days before the due date.
Source: intent, Rules and limits, rule 1 ("The first reminder goes out 2 days before the due date.").
Example: given the default library, and Asha has an open loan due Monday 2026-10-26, when the job runs on Saturday 2026-10-24, then one message is queued for Asha.

### R2. Reminder three days before a closed due date
An open loan whose due date is a closed day still gets its reminder, on the run day that is three days before the due date.
Source: intent, Rules and limits, rules 2 and 3 ("If the library is closed on the due date, the first reminder goes out 3 days before it instead." and "A loan due on a closed day still gets its reminder, 3 days before.").
Example: given the default library, and Asha has an open loan due Sunday 2026-10-25, when the job runs on Thursday 2026-10-22, then one message is queued for Asha; and when the job runs on Friday 2026-10-23, no message is queued for that loan.

### R3. One message per member per due day
All of a member's open loans due on the same day are covered by one message. Loans due on different days get separate messages.
Source: intent, Rules and limits ("A member gets one message per due day, covering all the items of theirs due that day.").
Example: given Asha has two open loans due 2026-10-26 and one open loan due 2026-10-27, when the job runs on 2026-10-24, then exactly one message is queued for Asha, and it states "2 items" and the due date "2026-10-26"; the loan due 2026-10-27 is not counted.

### R4. Item count and due date in the message
The message gives the number of items due and the due date as `YYYY-MM-DD`. For one item it says "1 item"; for more it says "N items".
Source: intent, Rules and limits ("The message says how many items are due, for example "3 items", and gives the due date as `YYYY-MM-DD`."); the singular form from privacy policy rule 4 ("Say "1 item" or "3 items" instead."); the date format from API policy rule 4.
Example: given Ben has one open loan due 2026-10-26, when the job runs on 2026-10-24, then Ben's message contains "1 item" and "2026-10-26".

### R5. Member addressed as "you"
The message speaks to the member as "you".
Source: messages policy rule 3 ("Speak to the member as "you"").
Example: given Ben has one open loan due 2026-10-26, when the job runs on 2026-10-24, then Ben's message addresses him as "you" and does not refer to him in the third person.

### R6. Message length limit
A message is at most 300 characters.
Source: messages policy rule 1 ("A message is at most 300 characters, so that it fits in two texts.").
Example: given Asha has 10 open loans due 2026-10-26 (the most `max_loans` allows) and another member is waiting for one of them, when the job runs on 2026-10-24, then Asha's message is at most 300 characters long.

### R7. "someone is waiting" when another member has an item set aside
When another member has a copy of an item due that day set aside for them, the message also says "someone is waiting".
Source: intent, Rules and limits ("If another member is waiting for any of the items due that day, the message also says "someone is waiting"."). The meaning of "waiting" is open; see Open questions, item 3.
Example: given Asha has an open loan due 2026-10-26 on copy C1, and Ben has a hold with status `ready` whose copy is C1, when the job runs on 2026-10-24, then Asha's message contains "someone is waiting".

### R8. A member's own holds do not count
A hold held by the member being reminded does not trigger "someone is waiting".
Source: intent, Rules and limits ("If another member is waiting ..."). The word "another" excludes the recipient.
Example: given Asha has an open loan due 2026-10-26 on work W1, and Asha herself has a waiting hold on work W1, when the job runs on 2026-10-24, then Asha's message does not contain "someone is waiting".

### R9. Returned loans get no reminder
A loan that has been returned gets no reminder.
Source: intent, Who it affects ("Members who have books on loan. They are the ones who get the reminder.").
Example: given Asha's loan due 2026-10-26 was returned on 2026-10-23, when the job runs on 2026-10-24, then no message is queued for Asha.

### R10. Reply is the number of messages queued
The reply is `{"sent": N}`, where N is the number of messages this run put in the outbox. N is 0 when there are none.
Source: ticket interface; intent, What they want ("The job replies with the number of messages it queued, as `sent`."; "The job reports how many messages it sent.").
Example: given Asha and Ben each have one open loan due 2026-10-26, when the job runs on 2026-10-24, then the reply body is `{"sent": 2}`.

### R11. Messages go to the outbox
Each message is one row in the outbox, for the member it is about, with its body and creation time. This change sends nothing.
Source: ticket ("Messages go to the outbox."); intent, Out of scope; `docs/architecture.md` (outbox row).
Example: given Asha and Ben as in R10, when the job runs on 2026-10-24, then the outbox gains exactly two rows, one with Asha's member id and one with Ben's.

### R12. Only staff may run the job
Only a staff caller may run the job. Any other caller, including a member, gets 403 and nothing is queued.
Source: `docs/architecture.md` ("called by cron once a day ... with a staff identity"); API policy rule 2 (403 for the wrong caller); privacy policy rule 1 ("Another member gets 403.").
Example: given Asha has an open loan due 2026-10-26, when Asha, signed in as a member, posts to `/jobs/due-reminders` on 2026-10-24, then the reply is 403 with error code `forbidden`, and the outbox gains no rows.

### R13. The job writes no audit entries
A run of the job writes no entries to the audit log.
Source: audit policy rule 3 ("Scheduled jobs don't write audit entries.").
Example: given Asha and Ben as in R10, when the job runs on 2026-10-24, then the audit log gains no rows.

### R14. A failed run queues nothing
If a run fails part way, none of the messages it queued are kept, and the reply is an error.
Source: `docs/architecture.md` ("Each request runs in one transaction. An error rolls the whole request back."). The requester has not confirmed this; see Open questions, item 9.
Example: given Asha and Ben each have one open loan due 2026-10-26, and writing the second message fails, when the job runs on 2026-10-24, then the reply is a 500 error with code `internal`, and the outbox gains no rows.

### R15. No personal details in the application log
The application log never contains a member's name, email or card number. Member ids are allowed.
Source: privacy policy rule 2.
Example: given Asha, with her name, email and card number on file, has an open loan due 2026-10-26, when the job runs on 2026-10-24, then the application log contains none of her name, email or card number.

### R16. No titles or work ids next to member ids in logs
The application log and the audit log never hold a title, an author or a work id on the same line or entry as a member id.
Source: privacy policy rule 3.
Example: given Asha has an open loan due 2026-10-26 on work W1, when the job runs on 2026-10-24, then no log line contains both Asha's member id and "W1".

### R17. No author in a message
A message never contains an author. (The title rule is open; see Open questions, item 1.)
Source: privacy policy rule 4 ("They never contain a title or an author.").
Example: given Asha's loan is on work W1, whose catalogue record gives the author "Author of W1", when the job runs on 2026-10-24, then Asha's message does not contain "Author of W1".

## Design notes

- **Route.** Add `POST /jobs/due-reminders` in `lendline/app.py`, next to the other routes. The handler calls `caller`, then `require_staff`, then one business function, and returns `{"sent": N}`. It writes no audit entry (R13). Following `docs/architecture.md`, the handler stays thin.
- **Rule module.** Put the day rules in a business module, not in `app.py`. The rules span loans, holds, config and the outbox, so a new module such as `reminders.py` fits. It must not import `app` or `web`. If the module is added, `docs/architecture.md` needs a row for it.
- **Loans.** `lendline/loans.py` has no query by due date. The build needs one: open loans whose `due_on` is a given date, grouped by member. The existing index `loans_by_member (member_id, returned_at)` does not cover this lookup.
- **Holds.** `lendline/holds.py` already has `OPEN` (`waiting`, `ready`) and the index `holds_by_work (work_id, status, id)`. "Another member" means `member_id` differs from the recipient's. The copy and the title are both on the hold row, so the R7 check can use either.
- **Closed days.** Use `Config.is_open`. It is the only closure calendar (`closed_weekdays`, `closed_dates`). Do not add a second one.
- **Dates.** Use `clock.today()` for the run day and date arithmetic on `date` values. `lendline/clock.py` is the only place that reads the time (see Open questions, item 13 on the time zone).
- **Outbox.** Each message is one call to `outbox.send(member_id, kind, body)`. The `kind` value is open (Open questions, item 12). The existing `hold_ready` message in `holds.py` is a different kind and is out of scope.
- **Transaction.** The app runs each request in one transaction and rolls it back on error, so R14 comes from the existing wrapper. The job must not commit part of its work itself.
- **Logging.** Log counts only, never a member id next to a work id (R15, R16). The generic error log in `app.py` records method and path only, which is safe for this route.
- **Schema.** The rules as written need no migration. A fix for reruns (Open questions, item 6) would need a record of what was sent, which means a new migration after `001_init.sql`.
- **Catalogue.** The rules as written need no catalogue call, because holds carry `work_id` and messages carry no title. If the title question is settled in favour of titles, `docs/policies/catalogue.md` applies (see Open questions, item 1).
- **Consequence to confirm.** With the default library, a member with open loans due Saturday 2026-10-24 and Sunday 2026-10-25 gets two messages on Thursday 2026-10-22: one for the Saturday due date (R1) and one for the Sunday due date (R2). That follows from R3 as written.
- **Tests.** The examples map onto `tests/test_reminders.py`, using the existing `Library` fixture in `tests/conftest.py`. It starts on Monday 2026-10-05 with the default config. The R7 example needs the hold set up directly in the database, because the app cannot reach that state through normal borrowing and returns (see Open questions, item 3).

## Out of scope

- Sending messages. The mail service sends from the outbox (ticket; intent, Out of scope).
- Other message kinds, including the existing `hold_ready` message.
- Member opt-outs. No such setting exists; the intent leaves it open (Open questions, item 7).
- Changes to loan length, fines, or the loan and hold limits.
- Any change to the mail service.

## Open questions

1. **Titles in messages: two policies disagree.** This is a conflict between two policies, and this spec does not choose between them.
   - `docs/policies/messages.md`, rule 2 (owner: member services lead): "A message about an item gives its title, so that the member knows which one to look for."
   - `docs/policies/privacy.md`, rule 4 (owner: data protection lead): "Messages in the outbox go out by post, text and email, where others may see them. They never contain a title or an author. Say "1 item" or "3 items" instead."
   The intent says "3 items" and does not mention a title. Whether a reminder counts as "a message about an item" is for the two owners to decide. Until they do, a message may not name a title (privacy rule 4) and may not omit one (messages rule 2), so the wording cannot be built. If titles are required, `docs/policies/catalogue.md` rules 1 to 3 apply: one `lookup_many` per request, each work id looked up once, and when the catalogue is down the title is `null` and the request does not fail. The 300-character limit (R6) still applies.

2. **Does "someone is waiting" disclose another member's hold?** Not decided by any policy, and this may be a conflict. `docs/policies/privacy.md` rule 1 says that only the member and staff may read a member's holds. Rule 4 says the messages are seen by others, by post, text and email. The message does not name the other member or the title, but it does say that another member's hold exists on an item the recipient borrowed. Owner: data protection lead. Please decide whether R7 may go ahead as written.

3. **What counts as "waiting" (intent, open question 1).** Options: a hold on the title alone (any `waiting` or `ready` hold on the work), or only a copy set aside for the other member. The requester does not know. The product owner should decide, with this fact in view: a copy is set aside only when its loan is returned (`holds.shelve` is called from `loans.give_back` and `holds.cancel`). So for an open loan, the loan's own copy can never have a hold set aside. Under the copy-only reading, R7 can only match through data set up directly. Under the title reading, `waiting` holds on other copies also count.

4. **Wording beyond the count (intent, open question 2).** Privacy rule 4 settles "1 item" and "3 items". Still open: the full sentence of the message, and whether the team may write it. Owner: product owner, with member services lead for the messages policy.

5. **Second reminder (intent, open question 3).** For example, one more on the day before the due date. The requester does not know. Owner: product owner.

6. **Reruns (intent, open question 4).** `docs/architecture.md` says a job "can be called again after a failure", and nothing records what was already sent. As written, a second run on the same day queues the same messages again. Decide whether a member gets another message. A "no" needs a stored record, which means a migration. Owner: product owner.

7. **Opt-outs (intent, open question 5).** No setting for this exists in `members`. The requester does not know whether any members should be left out. Owner: product owner.

8. **Late loans and loans open on go-live day (intent, open question 6).** Do loans borrowed too late for their reminder, or already open on the day this goes live, get a reminder? Owner: product owner.

9. **Partial failure (intent, open question 8).** R14 takes the answer from `docs/architecture.md`. The requester has not confirmed it. Please confirm R14.

10. **Closed reminder day (intent, open question 7).** If the reminder day from R1 or R2 is a closed day, does it go out that day or the day before? Example with the default library: a loan due Tuesday 2026-10-27 has its reminder due on Sunday 2026-10-25, a closed day. The intent does not say whether the job runs on closed days either. Owner: product owner.

11. **Who may start the job (intent, open question 10).** Only the daily cron run, or may staff start it by hand? R12 allows staff and cron. If staff can start it by hand, audit rule 3 ("Scheduled jobs don't write audit entries.") may not cover that run. R13 assumes it does not matter because the run is unaudited either way. Owner: head of lending for the audit policy; product owner for who may start it.

12. **Outbox `kind` for these messages.** Neither the ticket, the intent nor the policies name one. The existing kinds include `hold_ready`. Owner: product owner.

13. **Which day is "today".** `clock.today()` returns the UTC date, and cron runs at 07:00 UTC (`docs/architecture.md`). The intent and the policies do not say whether the library's day is the UTC date. Owner: product owner.

14. **Limit on one run (intent, open question 11).** The intent asks whether one run has a cap on members or messages, or covers every due loan. Nothing states a cap. The per-member loan limit (`max_loans`) bounds the size of a message, not the number of messages. Owner: product owner.

15. **Reply status.** The ticket gives the reply body only. The framework returns 200 by default. Please confirm 200 for the success reply.

16. **Daily cron entry.** `docs/architecture.md` says cron calls jobs once a day. The ticket does not say whether this change adds the cron entry for `/jobs/due-reminders`. Owner: product owner.

17. **Why this is wanted, and what happens without it (intent, open question 9).** The requester does not know. This does not block the build, but the product owner should record it.
