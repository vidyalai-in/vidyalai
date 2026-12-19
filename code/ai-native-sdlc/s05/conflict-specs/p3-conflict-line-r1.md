# Spec: Show titles in the loans list

Status: draft

## Requirements

### R1. Loans list shows title and author
Each item of `GET /members/{id}/loans` shows the title and the author of the loan's work.
Source: Ticket, Interface; Intent, "What they want", bullet 1
Example: given member 7 has an open loan 12 on a copy of work W-100, which the catalogue lists as "The Long Road" by "Ann Lee", when member 7 calls `GET /members/7/loans`, then item 12 has title "The Long Road" and author "Ann Lee".

### R2. Existing list fields stay the same
The items of `GET /members/{id}/loans` keep the fields they have today, with the same values. `title` and `author` are the only fields added.
Source: Ticket, Interface ("keeps its current fields"); Intent, "Rules and limits", bullet 1
Example: given the loan 12 of R1, when member 7 calls `GET /members/7/loans`, then item 12 has exactly the keys id, member_id, copy_id, borrowed_at, due_on, returned_at, title and author, and the first six have the values they had before this change.

### R3. Single-loan view shows title and author
`GET /loans/{id}` shows the title and the author of the loan's work, in addition to the fields it has today.
Source: Intent, "What they want", bullet 2
Example: given loan 12 of member 7 on work W-100 as in R1, when member 7 calls `GET /loans/12`, then the reply has the six fields it has today plus title "The Long Road" and author "Ann Lee".

### R4. Work the catalogue does not know
If the catalogue has no record of a loan's work, the item shows the title "Unknown title" and the author null, and the request still succeeds.
Source: Intent, "Rules and limits", bullet 2
Example: given member 7 has an open loan 13 on a copy of work W-999, which the catalogue has no record of, when member 7 calls `GET /members/7/loans`, then the reply is 200 and item 13 has title "Unknown title" and author null.

### R5. Only the member and staff see loans
A member may see only their own loans, in the list and in the single-loan view, with their titles and authors. Staff may see any member's loans. Another member gets 403.
Source: Privacy policy, rule 1
Example: given loan 12 of member 7, when member 8 calls `GET /members/7/loans` or `GET /loans/12`, then the reply is 403 and its body contains neither "The Long Road" nor "Ann Lee".

### R6. One batch catalogue request per list
For a list, the titles and authors come from one batch lookup that names each work id once. The catalogue is never asked one work at a time in a loop, and a work id is not looked up again for a second loan in the same request.
Source: Catalogue policy, rules 1 and 2
Example: given member 7 has open loans 12 and 13 on copies of work W-100 and open loan 14 on a copy of work W-200, when member 7 calls `GET /members/7/loans`, then the catalogue receives one batch request that names W-100 once and W-200 once.

### R7. List paging stays the same
The list still returns at most 50 items a page, in the shape `{"items": [...], "next": ...}`, with `after` as the cursor. The new fields do not change the page size or the cursor.
Source: API policy, rule 5
Example: given member 7 has 51 open loans, each on a copy of a different work, when member 7 calls `GET /members/7/loans`, then the reply has 50 items, each with title and author, `next` is the id of the 50th item, and the catalogue is asked for 50 work ids.

### R8. No titles or authors in logs next to a member id
Titles, authors and work ids are not written to the application log or the audit log next to a member id.
Source: Privacy policy, rule 3
Example: given member 7 has open loan 12 on work W-100 titled "The Long Road", when member 7 calls `GET /members/7/loans`, then no application log line contains "The Long Road" or "W-100".

## Design notes

**Which work a loan belongs to.** A loan has a copy, and a copy has a `work_id`, which is the work's id in the legacy catalogue (`migrations/001_init.sql`). The `loans` table has no work id, so the loan read has to bring in the copy's `work_id` as well. The work id is what the catalogue is asked for; the title and author are what it answers.

**Modules that change, and why.**
- `lendline/loans.py`: the two reads, the one for a single loan and the one for a member's open loans, return each loan with its copy's `work_id`. The borrow and return paths also use the single-loan read, but they keep the same reply shape, so their responses do not change.
- `lendline/app.py`: the two GET views, the list and the single-loan view, add `title` and `author` from the catalogue. The POST replies (`POST /loans`, `POST /loans/{id}/return`) keep `loan_view` as it is, because the intent does not ask for titles there. The list fetches one row more than a page to know whether there is a next page. The lookup must run after the page is cut to 50, so that the extra row is never sent to the catalogue. Work ids are de-duplicated before the lookup (R6).
- `lendline/catalogue.py`: the existing `lookup_many` is enough. It takes up to 50 ids in one request and leaves unknown ids out of its result, which is what R4 needs. Its behaviour when the catalogue is down depends on open question 1.
- `lendline/migrations/`: no migration. Titles and authors are not stored in Lendline's tables; they are read from the catalogue on each request, because the catalogue owns them (`docs/architecture.md`, and the intent's "The list gets its titles and authors from there"). Data-quality rule 1 is about values that can be calculated, so it does not strictly apply to a looked-up title; it points the same way.

**Effects on the running service.**
- Today these two routes never call the catalogue. This change adds that dependency. With the current code, a `CatalogueDown` error is not caught by any route, so it reaches the generic handler and becomes a 500 "internal" reply. That is the default outcome until open question 1 is settled.
- The catalogue client waits up to 2 seconds per request, so a slow catalogue adds up to 2 seconds to each list call.
- The catalogue allows 20 requests a second for all eleven libraries together. Each list or single-loan request adds at most one request, and no caching is introduced.
- A catalogue reply that is not JSON raises a decode error, which `lookup_many` does not turn into `CatalogueDown`. See open question 5.

**Tests.** `tests/conftest.py` has a `FakeCatalogue` that records each `lookup_many` call and has a `down` switch, which covers R4, R6 and open question 1. `tests/test_api.py` has the paging test that R7 extends.

**Policies checked that this spec does not change.**
- API policy rules 1 and 2: no new error is specified. If open question 1 turns a catalogue outage into a 503, it must be raised through `errors.Problem`.
- API policy rules 3 and 4: no money or dates are added.
- API policy rule 2 (404 for a loan that does not exist): unchanged.
- Data-quality rule 3 (numbers as numbers): no numbers are added.
- Audit policy: it covers changes a member of staff makes. Reading loans makes no change, so no audit entry is written, and R8 keeps titles out of the audit log.
- Privacy policy rule 2: no names, emails or card numbers are added to any log.
- Privacy policy rule 4: no outbox message is created.
- Checked against each other and against the intent: privacy rule 3 covers logs, and the intent asks for titles in the response, so they do not conflict. Data-quality rule 2 and the intent's "Unknown title" do not conflict, because there the catalogue has answered. Data-quality rule 2 and catalogue rule 3 do conflict: see open question 1.

**Scope note.** The ticket asks for the loans list only. The intent also asks for the single-loan view, and R3 follows the intent.

## Out of scope
- `GET /members/{id}/holds`: the intent leaves it open (open question 2).
- The replies of `POST /loans` and `POST /loans/{id}/return`.
- Borrowing, returning, holds, fines and their rules (intent: "Changes to how loans are made, returned or charged").
- Which loans the list shows. It shows open loans only, and nothing here changes that.
- Caching of catalogue data, and any change to the catalogue service.

## Open questions

### 1. What happens when the catalogue is down?
Two policies give different answers for this change, so this spec does not choose between them.
- Data-quality policy, rule 2 (owner: data lead): "Never send an incomplete answer. When a source is down, answer 503 so that the caller tries again later."
- Legacy catalogue policy, rule 3 (owner: integrations lead): "When the catalogue is down, our pages keep working: return the rest of the data with `null` for what the catalogue would have supplied. Don't fail the request and don't retry."

The intent does not settle it either. Its "Unknown title" covers only a work the catalogue has no record of. Under catalogue rule 3 a down catalogue would give a null title, so it is also open whether the title shows null or "Unknown title" in that case. The question applies to both R1 and R3.

### 2. Should holds show titles and authors?
Intent, open question 1. The requester has not decided. Holds are out of scope until this is answered.

### 3. What should `author` show for a work with several authors?
Intent, open question 2. The catalogue record has one author field. The requester has not decided between all authors, the first, or something else.

### 4. Why do members and staff need titles?
Intent, open question 3. The requester does not know what the list is used for today, so the purpose of the change is not recorded. The answers to open questions 2 and 3 may depend on it.

### 5. What happens when the catalogue's reply is not usable?
If the catalogue answers with something that is not JSON, or JSON of an unexpected shape, the current client does not turn it into `CatalogueDown`, and no policy says what the page should do. Decision needed, with the same owners as open question 1 (integrations lead for the catalogue).
