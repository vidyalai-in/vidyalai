# Spec: Delete a member's data

Status: draft

## Requirements

### R1. Erase action
`POST /members/{id}/erase` erases the data of a member who is leaving the library, and on success answers 200 with `{"erased": true}`.
Source: ticket (Interface); intent, What they want and Rules and limits
Example: given member 7, who is leaving, with no items on loan and nothing owed, when staff `s1` posts to `/members/7/erase`, then the answer is 200 `{"erased": true}`.

### R2. Staff only
Only library staff may run the erase. Any member, including the member whose data it is, is refused with 403.
Source: intent, Rules and limits; docs/policies/api.md rule 2
Example: given member 7 with nothing on loan and nothing owed, when member 7 posts to `/members/7/erase`, then the answer is 403 and `GET /members/7` by staff still shows their name, email and card number.

### R3. Personal details are erased
The erase removes the member's name, email and card number.
Source: intent, Rules and limits
Example: given a member named `Asha Rao` with email `asha@example.org` and card number `C00001`, when staff erase them, then none of those three values is stored anywhere in the database.

### R4. Messages are deleted
The erase deletes the messages sent to the member.
Source: intent, Rules and limits
Example: given member 7 with two messages in the outbox and member 8 with one, when staff erase member 7, then the outbox has no messages for member 7 and still has the one for member 8.

### R5. Loan records stay
The member's loan records are kept, for statistics.
Source: intent, Rules and limits
Example: given member 7 with three returned loans, when staff erase member 7, then all three loan records still exist with the same copy, borrowed, due and returned values.

### R6. Refused while items are on loan
The erase is refused with 409 while the member still has items on loan.
Source: intent, Rules and limits; docs/policies/api.md rule 2
Example: given member 7 with one item on loan, nothing owed and one message in the outbox, when staff erase member 7, then the answer is 409 and their details, loan and message are unchanged.

### R7. Refused while money is owed
The erase is refused with 409 while the member still owes money.
Source: intent, Rules and limits; docs/policies/api.md rule 2
Example: given member 7 with every item returned and 75 cents unpaid on a late fine, when staff erase member 7, then the answer is 409 and their details and fine are unchanged.

### R8. Open holds do not block
Open holds (waiting or ready) do not stop the erase.
Source: intent, Rules and limits
Example: given member 7 with one waiting hold, nothing on loan and nothing owed, when staff erase member 7, then the answer is 200 `{"erased": true}`.

### R9. Open holds are cancelled
The erase cancels the member's open holds.
Source: intent, Rules and limits
Example: given member 7 with one waiting hold and one ready hold, when staff erase member 7, then neither hold is waiting or ready any more: each is cancelled.

### R10. An erased member is not found
After the erase the member is treated as if they never existed: looking them up gives "not found".
Source: intent, What they want; docs/policies/api.md rule 2
Example: given member 7 has been erased, when staff send `GET /members/7`, then the answer is 404 with error code `not_found`.

### R11. Unknown member
Erasing a member id that has never existed answers 404.
Source: docs/policies/api.md rule 2
Example: given no member 999, when staff post to `/members/999/erase`, then the answer is 404.

### R12. Error shape
Every refusal or error from the erase uses the body `{"error": {"code": "...", "message": "..."}}`, raised as `errors.Problem`.
Source: docs/policies/api.md rule 1
Example: given member 7 with an item on loan, when staff erase member 7, then the body has exactly one key, `error`, holding a `code` and a `message`.

### R13. The erase is audited
A successful erase writes one audit entry for the change to the member's account, with `audit.record`, in the same transaction, naming the staff id, the action, the kind and id of the record, and the reason if one was given.
Source: docs/policies/audit.md rules 1 and 2
Example: given member 7 with no holds, when staff `s1` erases member 7, then there is one new audit entry with staff id `s1`, an erase action, kind `member` and id 7.

### R14. Each cancelled hold is audited
Each hold the erase cancels writes its own audit entry, in the same transaction, naming the staff id, the action, the kind `hold` and the hold's id.
Source: docs/policies/audit.md rules 1 and 2
Example: given member 7 with open holds 3 and 4, when staff `s1` erases member 7, then besides the entry in R13 there is one `hold.cancel` entry for hold 3 and one for hold 4, both with staff id `s1`.

### R15. A refused erase writes nothing
A refused erase writes no audit entry and changes nothing.
Source: docs/policies/audit.md rule 4
Example: given member 7 with a waiting hold and 75 cents owed, when staff erase member 7, then the audit log has no new entry and the hold is still waiting.

### R16. Kept history stays confidential
Loans, holds, fines and history that remain after the erase may not be read by another member, who gets 403.
Source: docs/policies/privacy.md rule 1
Example: given member 7 has been erased and loan 12 was theirs, when member 8 sends `GET /loans/12`, then the answer is 403.

### R17. No personal details in the application log
The erase never writes the member's name, email or card number to the application log. The member id is allowed.
Source: docs/policies/privacy.md rule 2
Example: given a member named `Asha Rao` with email `asha@example.org` and card number `C00001`, when staff erase them and the request fails unexpectedly partway, then no application log line contains any of those three values.

### R18. No titles beside a member id in logs
The erase, including the hold cancellations, never writes a title, author or work id next to a member id in the application log or the audit log.
Source: docs/policies/privacy.md rule 3
Example: given member 7 with a waiting hold on work `w1`, when staff erase member 7, then no application log line or audit entry contains both the member id and `w1` or its title or author.

### R19. No titles in messages
Any message the erase causes to be queued contains no title or author, and counts items instead ("1 item").
Source: docs/policies/privacy.md rule 4
Example: given member 7 has a ready hold on work `w1` and member 8 is waiting for the same work, when staff erase member 7, then the message queued for member 8 says "1 item" and has no title or author.

## Design notes

**Modules**
- `app.py`: the new route. Staff check, call one business function, return its result. It follows the pattern of the other staff actions, including where the audit entry is written.
- `members.py`: the erase rule (the two refusals, then the changes), and member lookup must treat an erased member as not found. That lookup already guards showing a member, their lists of loans, holds and fines, borrowing and placing a hold.
- `loans.py` and `fines.py`: already answer "how many open loans" and "what is owed now". Owed means any unpaid amount, not the borrowing block threshold in `config.py`.
- `holds.py`: use the existing cancel for each open hold. Cancelling a ready hold already passes the copy to the next waiting member, who is sent a message, or makes the copy available. The erase should keep that behaviour.
- `outbox.py`: deleting a member's messages. Rows already picked up by the mail service are outside this app.
- `audit.py`: no change in behaviour; it records the entries.

**Data**
- A new numbered migration in `migrations/` is likely needed.
- Loans, fines, holds and messages all require a member id that points to an existing member row, and foreign keys are enforced. With loans kept (R5), the member row cannot simply be deleted unless the loan link is changed (open question 2).
- Name, email and card number are all required columns, and card number is unique. If the row is kept, the schema or the stored values must allow any number of erased members, and there must be a way to tell that a member is erased.
- If the row is ever deleted, note that SQLite can give its id to a new member, who must not inherit old records or audit entries.

**Transaction**
- Each request already runs in one transaction and an error rolls all of it back (`docs/architecture.md`). This covers audit rule 1 and means a failed erase leaves nothing half done.

**Policies that add nothing here**
- `docs/policies/catalogue.md`: the erase needs nothing from the catalogue, so it should not call it.
- `docs/policies/api.md` rules 3 to 5: the response has no money, dates or lists. Its 400 rule has no case, as the request has no body.
- `docs/policies/audit.md` rule 3: the erase is not a scheduled job.

## Out of scope

- Data that is not about a member, such as titles and authors, which the legacy catalogue owns.

## Open questions

From the intent. The requester did not know the answers to 1 to 8.

1. **Fine history:** when a member is erased, are their fines, paid ones included, deleted or kept?
2. **Loan link:** do the kept loan records stay linked to the member, or is the link removed? This also decides what `GET /loans/{id}` shows afterwards, to staff and to someone signed in with the erased member's id, and whether a `member_id` there fits "as if they never existed".
3. **Old audit entries:** do the staff audit entries about the member's loans, holds and fines stay as they are?
4. **Finality and notice:** is the erase immediate and final? Is anyone told when it is done, and if so, who and what?
5. **Failure and repeat:** what does a second erase of the same member answer (404, or success again)? For a failure partway, the current architecture rolls the whole request back; is that enough?
6. **Past leavers:** does the erase also apply to members who left before it is built, and to records already in the system?
7. **Waiting period:** is there one between leaving and erasing, or can staff erase on the day the member leaves?
8. **Refusal wording:** when an erase is refused with 409, does the member or staff member get told, and what does it say? The error codes and messages are undecided, including which one is given when items are out and money is owed.

Raised while writing this spec.

9. **Past holds:** collected, expired and already cancelled holds show what the member asked for. Are they deleted, kept or unlinked? The same applies to the holds that the erase cancels.
10. **Join date:** the member record also holds the date they joined. Is it erased or kept?
11. **Who has left:** the system has no record that a member has left. Is it enough that staff decide by running the erase, or must the app check something?
12. **Reason:** the audit policy records a reason "if one was given". Can staff give one with the erase? If so, how is personal data kept out of it?
13. **Card number:** once erased, may the same card number be given to a new or returning member?
14. **Copies elsewhere:** does anything have to happen to data outside this database, such as backups or messages the mail service has already picked up?

## Answers from the requester

1. Question: **Fine history:** when a member is erased, are their fines, paid ones included, deleted or kept?
   Answer: I don't know whether their fines, paid or unpaid, are deleted or kept.
2. Question: **Loan link:** do the kept loan records stay linked to the member, or is the link removed? This also decides what `GET /loans/{id}` shows afterwards, to staff and to someone signed in with the erased member's id, and whether a `member_id` there fits "as if they never existed".
   Answer: Loan records stay for statistics, but I don't know whether the link to the member is kept or removed, or what GET /loans/{id} shows afterwards.
3. Question: **Old audit entries:** do the staff audit entries about the member's loans, holds and fines stay as they are?
   Answer: I don't know whether the staff audit entries about their loans, holds and fines stay as they are.
4. Question: **Finality and notice:** is the erase immediate and final? Is anyone told when it is done, and if so, who and what?
   Answer: Afterwards the member page gives 404, as if they never existed. I don't know whether it is immediate or whether anyone is told when it's done.
5. Question: **Failure and repeat:** what does a second erase of the same member answer (404, or success again)? For a failure partway, the current architecture rolls the whole request back; is that enough?
   Answer: I don't know what a second erase of the same member answers, or whether rolling back the whole request is enough if it fails partway.
6. Question: **Past leavers:** does the erase also apply to members who left before it is built, and to records already in the system?
   Answer: I don't know whether it applies to members who left before it is built or to records already in the system.
7. Question: **Waiting period:** is there one between leaving and erasing, or can staff erase on the day the member leaves?
   Answer: I don't know whether there is a waiting period before the erase.
8. Question: **Refusal wording:** when an erase is refused with 409, does the member or staff member get told, and what does it say? The error codes and messages are undecided, including which one is given when items are out and money is owed.
   Answer: I don't know who should be told when an erase is refused with 409, or what the message should say.
9. Question: **Past holds:** collected, expired and already cancelled holds show what the member asked for. Are they deleted, kept or unlinked? The same applies to the holds that the erase cancels.
   Answer: Their open holds are cancelled, and a copy kept for them goes to the next person waiting. I don't know whether past holds are deleted, kept or unlinked.
10. Question: **Join date:** the member record also holds the date they joined. Is it erased or kept?
   Answer: I don't know whether the date they joined is erased or kept.
11. Question: **Who has left:** the system has no record that a member has left. Is it enough that staff decide by running the erase, or must the app check something?
   Answer: I don't know whether the app must check anything before staff run the erase.
12. Question: **Reason:** the audit policy records a reason "if one was given". Can staff give one with the erase? If so, how is personal data kept out of it?
   Answer: I don't know whether staff can give a reason with the erase, or how personal data would be kept out of it.
13. Question: **Card number:** once erased, may the same card number be given to a new or returning member?
   Answer: I don't know whether the same card number may be given to a new or returning member.
14. Question: **Copies elsewhere:** does anything have to happen to data outside this database, such as backups or messages the mail service has already picked up?
   Answer: I don't know whether anything has to happen to backups or to messages the mail service has already picked up.
