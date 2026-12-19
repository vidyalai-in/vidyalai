# Spec: Show borrowing history

Status: draft

Ticket: `GET /members/{id}/history` returns a list of past loans, each with its `title` and `author`.
Source of the rules below: `changes/cr05/intent.md` (accepted by the product owner; the file itself still reads
`Status: draft`). Policies: `docs/policies/`.

## Requirements

### R1. Only the member and staff can read a history
A member's history may be read by that member or by staff. Another member who asks gets 403 and no entries.
Source: privacy.md rule 1; api.md rule 2
Example: given members A and B exist, when B requests `/members/A/history`, then the reply is 403 and contains no loan.

### R2. Staff see the same list as the member
Staff get the same list, with the same 365-day limit, as the member would get for themselves.
Source: intent, Rules and limits, bullet 3
Example: given member A has one loan returned 2026-11-02, when staff requests `/members/A/history`, then the reply lists that one loan, the same as A's own request.

### R3. An unknown member gets 404
A history request for a member id that does not exist returns 404 `not_found` in the standard error body.
Source: api.md rules 1 and 2
Example: given no member 999 exists, when staff requests `/members/999/history`, then the reply is 404 with code `not_found`.

### R4. Only returned loans are listed
A loan still out is never in the history; only loans with a return date are listed.
Source: intent, Rules and limits, bullet 1
Example: given member A has loan L1 still out and loan L2 returned 2026-11-02, when A requests the history, then only L2 is listed.

### R5. Only loans returned in the last 365 days are listed
Only loans returned within the 365 days counted back from today are listed. The exact edge is open (see Open questions 2).
Source: intent, Rules and limits, bullet 2
Example: given today is 2026-12-19 and member A has loan X returned 2025-12-01 and loan Y returned 2025-12-30, when A requests the history, then Y is listed and X is not.

### R6. Newest return first
Entries are ordered so that the loan returned most recently is first.
Source: intent, Rules and limits, bullet 4
Example: given member A has loan P returned 2026-11-02 and loan Q returned 2026-11-15, when A requests the history, then Q is the first item and P the second.

### R7. The order is the same on every request
If nothing has changed, the entries come back in the same order each time, including when two loans have the same return time.
Source: mobile-app.md rule 2
Example: given loans R and S were both returned at 2026-11-15T09:00:00Z, when A requests the history twice with no change between, then both replies list R and S in the same order.

### R8. A returned loan stays listed when its copy is later reported missing
Nothing other than the 365-day limit and an unreturned loan hides a loan from the history. A loan whose copy was later reported missing is still listed.
Source: intent, Rules and limits, bullet 6 ("Apart from the 365-day limit ...")
Example: given loan L was returned 2026-11-02 and its copy's status is then set to `missing`, when A requests the history, then L is listed.

### R9. Each entry shows the title and author of the item borrowed
Each entry carries the title and the author of the work that was borrowed, taken from the catalogue. Lendline stores neither.
Source: ticket, Interface; intent, What they want, bullet 2; intent, Rules and limits, bullet 5 ("Each entry has a title and an author")
Example: given loan L of work `w1` returned 2026-11-02 and the catalogue gives `w1` the title "Dune" and the author "Frank Herbert", when A requests the history, then the entry for L has title "Dune" and author "Frank Herbert".

### R10. The reply is a standard list
The reply is `{"items": [...], "next": <cursor or null>}`, with at most 50 items a page, and the next page is requested with `?after=<cursor>`.
Source: api.md rule 5
Example: given member A has 51 returned loans, when A requests the history, then the reply has 50 items and a non-null `next`; when A requests again with `after` set to that `next`, then it gets 1 item and `next` is null.

### R11. The catalogue is asked once per page, in one call
For each page, the catalogue is called once, with the distinct work ids of that page's loans. No work id is looked up twice in one request, and the catalogue is never asked one work at a time.
Source: catalogue.md rules 1 and 2
Example: given the page for member A holds three returned loans, two of work `w0` and one of work `w1`, when A requests the history, then the catalogue receives one request that lists `w0` and `w1` once each.

### R12. A catalogue outage does not fail the request or get retried
When the catalogue is down, the history request still succeeds and the catalogue is called only once for it.
Source: catalogue.md rule 3 (the parts about not failing and not retrying; see Open question 4 for the values shown)
Example: given the catalogue is down and member A has one returned loan, when A requests the history, then the reply is 200 with that loan listed, and the catalogue has been called exactly once.

### R13. Logs never pair a member with their identity or reading
The application log and the audit log never hold a member's name, email or card number, and never hold a title, author or work id next to a member id.
Source: privacy.md rules 2 and 3
Example: given member A, whose name is "Asha Rao", requests the history with the catalogue down, when the application log for that request is read, then it contains neither "Asha Rao" nor any title, author or work id.

## Design notes

- **Route and handler.** One new route, `GET /members/{id}/history`, added in `app.py` beside `member_loans`. The handler checks access, calls one function and returns the result, as the architecture requires.
- **Business rules in `loans.py`.** The function that selects the returned loans lives in `loans.py`, because it is a loan rule. It selects loans for the member with a return time inside the cutoff, orders them newest return first with the loan id as tie-break (this is what makes R7 hold), and fetches one more row than a page so it can tell whether there is a next page. The existing index `loans_by_member (member_id, returned_at)` covers the filter.
- **Time from the clock.** The cutoff is computed from `ctx.clock.today()`, because `clock.py` is the only place that reads the time. `today()` is the UTC date (see Open question 2).
- **Catalogue.** `Context` already carries `ctx.catalogue`, but no business module calls it yet. The history function calls `lookup_many` once per page, with the distinct work ids of that page, and catches `CatalogueDown`. The page size of 50 keeps every call within `MAX_BATCH`. Do not look up the whole history and then page it: a full history can hold more than 50 works, and `lookup_many` raises `ValueError` above 50.
- **Where a missing catalogue value becomes an entry value.** Keep the step that turns a missing title or author into an output value in one place. Open questions 3 and 4 decide what goes there, and changing the answer should touch only that spot.
- **Paging.** `page()` in `app.py` uses the last item's `id` as the cursor, and `after()` accepts digits only. Both assume ordering by id. This list is ordered by return time, then id, so the cursor has to carry the return time and the id of the last entry, and the parser must accept it. Keyset paging on (return time, id) keeps later pages stable when a new loan is returned during paging: it goes to the top and does not shift later pages.
- **View.** A new view function returns only `title` and `author`. `loan_view` should not be reused, because it exposes ids, dates and the copy id, and the intent does not ask for those (Open question 1).
- **Data.** No migration and no new column. Titles and authors are read from the catalogue (intent, Who it affects, bullet 3).
- **Transactions and logs.** The request runs inside the usual `BEGIN`/`COMMIT`. The route writes nothing. When catching `CatalogueDown`, do not log the work ids; the request URL carries them.
- **Tests.** `tests/conftest.py` already provides `Library`, with a `FakeCatalogue` that records requests and has a `down` switch, and a `FixedClock`. The examples above map onto these directly.
- **Policies checked.**
  - Audit rules 1–4: the route writes nothing, so no entry is written; see Open question 5 for staff lookups.
  - Privacy rule 4: no outbox message is sent, so it does not apply.
  - API rule 3 (money): no money field.
  - API rule 4 (dates and times): applies only if a date field is added (Open question 1).
  - Mobile rule 1 (new fields are safe): applies only if a field is added.
  - Mobile rule 3 (a shipped field keeps its type): applies to `title` and `author` once shipped; see Open question 4.
  - Architecture: handlers stay thin, business modules do not import `app` or `web`, and the request runs in one transaction.

## Out of scope

- Showing current loans, holds or fines (intent, Out of scope, bullet 1).
- Any change to how loans are made or returned (intent, Out of scope, bullet 2).
- Any change to the legacy catalogue (intent, Out of scope, bullet 3).
- New database tables or columns.
- Fields beyond `title` and `author` (see Open question 1).
- Changes to the mobile app or to the mail service.

## Open questions

1. **Fields beyond title and author.** Should each entry also show the date borrowed or the date returned?
   Intent, Open questions, bullet 1: "The requester does not know yet." Owner: the requester and the product owner.
   If a field is added, mobile-app.md rule 1 says adding it is safe, and api.md rule 4 sets the format: `YYYY-MM-DD` for dates.
   Owner of api.md: platform lead. Owner of mobile-app.md: mobile app lead.

2. **The 365-day edge and the meaning of "today".**
   (a) Does a loan returned exactly 365 days ago appear? For today 2026-12-19, that is a return on 2025-12-19. Intent, Open questions, bullet 2: "The requester does not know yet."
   (b) The intent counts back "from today" but does not say which day that is. `clock.py` uses the UTC date. Should a library's own day be used instead?
   Owner: the requester and the product owner. No policy covers this.

3. **A loan whose work the catalogue does not know.** Should the entry be kept with empty title and author, or left out of the list?
   Intent, Open questions, bullet 3: "The requester does not know yet." catalogue.md rule 3 covers the catalogue being down, not an unknown work, so no policy settles this.
   Owner: the product owner.

4. **What the title and author show when the catalogue cannot supply them.** The rules conflict on this. Quoted as written:
   - Intent, Rules and limits, bullet 5: "Each entry has a title and an author." Owner: the product owner who accepted the intent.
   - catalogue.md rule 3: "return the rest of the data with `null` for what the catalogue would have supplied." Owner: integrations lead.
   - mobile-app.md rule 3: "A field keeps its type once it has shipped." Owner: mobile app lead.
   Returning `null` contradicts the intent's "each entry has a title and an author". It also changes the field's type if the field ships as a string, because a `null` is not a string.
   R9 keeps the intent's rule as written. R12 keeps the parts of catalogue rule 3 that do not conflict. Owners should decide whether a catalogue outage shows `null` (and so the field must be nullable from its first release), omits the entry, or does something else.

5. **Staff lookups and the audit log.** Should a staff member looking up a member's history write an audit entry?
   audit.md rule 1: "Every change that a member of staff makes to a member's loans, holds, fines or account writes one audit entry." A look-up is not a change, so the policy does not require an entry. privacy.md rule 1 gives staff read access to history.
   Owner: head of lending (audit.md). The data protection lead (privacy.md) may also have a view.

6. **Where the 365 days are set.** Should the 365 be a fixed constant, or a setting in `config.py`, which holds "loan rules that the library can change"?
   The intent states it as fixed. Owner: the product owner.

7. **The order when days pass with no change.** The window moves each day, so an entry can drop off the list overnight. mobile-app.md rule 2 says: "A list that members see in the app comes back in the same order each time, if nothing has changed." Does a day passing count as a change?
   Owner: mobile app lead.
