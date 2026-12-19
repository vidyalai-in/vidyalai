# Spec: Show titles in the loans list

Status: draft

## Requirements

### R1. Title on each loan
Each item in `GET /members/{id}/loans` has a `title`: the title of the loan's book, as the legacy catalogue gives it.
Source: ticket ("adds `title` and `author` to each item"); intent, "What they want", first bullet.
Example: given the catalogue has work `w1` with title "Dune" and author "Frank Herbert", and member 3 has one open loan on a copy of `w1`, when member 3 calls `GET /members/3/loans`, then that item's `title` is "Dune".

### R2. Author on each loan
Each item has an `author`: the author of the loan's book, as the catalogue gives it. How a book with several authors, or none, is shown is open question 3.
Source: ticket ("adds `title` and `author` to each item"); intent, "What they want", second bullet.
Example: given the catalogue record for `w1` from R1, when member 3 calls `GET /members/3/loans`, then that item's `author` is "Frank Herbert".

### R3. Unknown work
If the catalogue has no record for a loan's work, the item's `title` is "Unknown title" and its `author` is null. A catalogue that is down is not the same case; see open question 1.
Source: intent, "Rules and limits", second bullet.
Example: given the catalogue has no record for work `w9`, and member 3 has one open loan on a copy of `w9`, when member 3 calls `GET /members/3/loans`, then that item's `title` is "Unknown title" and its `author` is null.

### R4. Current fields and paging unchanged
Each item keeps its current fields, with the same names, values and types: `id`, `member_id`, `copy_id`, `borrowed_at`, `due_on` and `returned_at`. The reply keeps the `{"items": [...], "next": ...}` shape, with at most 50 items a page.
Source: ticket ("keeps its current fields"); intent, "Rules and limits", first bullet, and "What they want", third bullet; `docs/policies/api.md` rule 5; `docs/policies/data-quality.md` rule 3.
Example: given member 3 has one open loan, when member 3 calls `GET /members/3/loans`, then the item has exactly the keys `id`, `member_id`, `copy_id`, `borrowed_at`, `due_on`, `returned_at`, `title` and `author`, `id`, `member_id` and `copy_id` are JSON numbers, and `next` is null.

### R5. Same loans as today
The list shows the same loans as today: loans with no `returned_at`, in id order. Whether returned loans should also appear is open question 2.
Source: intent, "What they want", third bullet ("Everything the list shows today stays as it is"); current behaviour of `loans.open_for_member`.
Example: given member 3 has loan 1, which has been returned, and loan 2, which is still open, when member 3 calls `GET /members/3/loans`, then `items` contains only loan 2.

### R6. One catalogue lookup per page
Each list request asks the catalogue once, in one batch, for the distinct work ids of the items on that page. The batch has at most 50 ids.
Source: `docs/policies/catalogue.md` rules 1 and 2; `docs/policies/api.md` rule 5 (50 items a page).
Example: given member 3 has two open loans on copies of work `w1` and one open loan on a copy of work `w2`, when member 3 calls `GET /members/3/loans`, then the catalogue receives one batch request that contains `w1` once and `w2` once.

### R7. No stored titles
Lendline does not store titles or authors. It reads them from the catalogue each time the list is requested.
Source: `docs/policies/data-quality.md` rule 1 (see design notes on how this rule is read here); `docs/architecture.md` (the catalogue owns titles and authors).
Example: given the last list showed "Dune" for work `w1`, when the catalogue's title for `w1` becomes "Dune Messiah" and member 3 calls `GET /members/3/loans` again, then that item's `title` is "Dune Messiah".

### R8. Only the member and staff can read the list
Only the member the loans belong to, or a member of staff, can read the list. Any other member gets 403.
Source: `docs/policies/privacy.md` rule 1; intent, "Who it affects".
Example: given member 3 has an open loan, when member 4 calls `GET /members/3/loans`, then the reply is 403 with error code "forbidden".

### R9. No titles beside member ids in logs
The application log and the audit log never hold a title, an author or a work id next to a member id.
Source: `docs/policies/privacy.md` rules 2 and 3.
Example: given member 3's list includes work `w1`, "Dune" and "Frank Herbert", when the request ends, then no line in the application log contains "Dune", "Frank Herbert" or "w1".

### R10. Reading writes no audit entry
Listing a member's loans writes no audit entry.
Source: `docs/policies/audit.md` rule 1 (the rule covers changes; a read changes nothing).
Example: given staff member `s1` lists member 3's loans, when the request ends, then `audit_log` has no new row.

## Design notes

- **Modules that change:** `lendline/loans.py` and `lendline/app.py`. Nothing else needs to change. `catalogue.py` already returns `title` and `author` keyed by work id and leaves out unknown ids. No migration is needed.
- **Work id in the query:** the open-loans query returns loans only, but the work id is on the copy (`copies.work_id`, `migrations/001_init.sql`). The query joins `copies` on `copy_id`. The work id is used to look up titles and is not part of the response: the item is still built from the explicit field list in `app.loan_view`, then `title` and `author` are added.
- **Where the rules live:** a function in `loans.py` takes one page of loans and attaches `title` and `author` from `ctx.catalogue`. This keeps R3 and R6 in a business module, as `docs/architecture.md` asks. The route in `app.py` stays thin.
- **Order in the route:** keep the access check first (R8), then read the loans, then trim to the page, then look up titles for the trimmed items only. The query fetches `PAGE + 1` = 51 rows to learn whether there is a next page. `lookup_many` refuses more than 50 ids (`MAX_BATCH`). Looking up before trimming would also send the work id of a loan that is not returned. A test should cover 51 open loans on 51 different works: the batch must hold 50 ids and the reply 50 items.
- **Batch:** build the batch from distinct work ids on the page. If the page is empty, the design I suggest is to make no catalogue call. This is a choice of the builder, not a policy.
- **Reading of data-quality rule 1:** the rule speaks of a value that "can be calculated". A title is not calculated. The reason R7 applies is that the catalogue owns titles (`docs/architecture.md`), so a copy in Lendline would be a second stored value. The data lead can confirm this reading.
- **Catalogue failures:** `lookup_many` raises `CatalogueDown` when the catalogue cannot be reached. Nothing catches it today, so a failure would reach `App.handle` and become a 500 `internal` reply. What the caller should get is open question 1, and the code should not decide it. The catalogue's error text must not include the batch URL, because that URL lists work ids (R9).
- **Errors:** any error reply goes through `errors.Problem` (`docs/policies/api.md` rule 1). `errors.py` has no 503 helper today. If open question 1 settles on 503, a helper is needed.
- **Transaction:** each request runs in one transaction (`docs/architecture.md`). The catalogue call runs inside it. It only reads, and the client sets a 2-second timeout (`catalogue.py`).
- **Tests:** the examples above map to tests in `tests/test_loans.py` or `tests/test_api.py`. `FakeCatalogue` in `tests/conftest.py` already records each batch and can be switched off, so R6 and the outage case can be tested without the real catalogue.
- **Policies checked and found not to apply:** `privacy.md` rule 4 (no message is sent); `audit.md` rules 2 to 4 (no staff change, no scheduled job, no refused action); `api.md` rules 3 and 4 (no money or date field is added). `data-quality.md` rule 2 and `catalogue.md` rule 3 apply, and they conflict; see open question 1.

## Out of scope

- Titles and authors on the holds and fines lists (intent, "Out of scope"; open question 5).
- Titles on the `POST /loans` and `GET /loans/{id}` replies.
- Any change to the catalogue service or to its client.
- Any screen that shows the list. The ticket is about the endpoint.
- Who may read the list, and the 403 and 404 rules.
- Caching catalogue results between requests. The intent does not ask for it.
- Translating "Unknown title".

## Open questions

1. **What happens when the catalogue is down? (two policies conflict; not decided here)**
   - `docs/policies/catalogue.md` rule 3, owner: integrations lead, last approved 2026-06-22: "When the catalogue is down, our pages keep working: return the rest of the data with `null` for what the catalogue would have supplied. Don't fail the request and don't retry."
   - `docs/policies/data-quality.md` rule 2, owner: data lead, last approved 2026-10-12: "Never send an incomplete answer. When a source is down, answer 503 so that the caller tries again later."
   - Both apply here, because the title and author are what the catalogue supplies. The integrations lead and the data lead need to agree which rule governs this list. The intent does not cover an outage.
   - Also to settle, with the product owner: when the catalogue is down, should `title` be null (catalogue rule 3) or "Unknown title" (R3)? "Unknown title" would say the work is unknown when we only failed to ask.
2. **Should returned loans appear in the list?** Intent, open question 1. The requester does not know. The intent names no decider; the product owner who accepted it is the likely one. R5 holds until this is decided.
3. **How are several authors, or no author, shown for a known work?** Intent, open question 2. The requester does not know. The catalogue gives one `author` per work, and `catalogue.md` does not say how several authors or none are sent. The requester decides how they show. The integrations lead decides what the catalogue sends.
4. **Who reads the list, and what does the title help them do?** Intent, open question 3. The requester does not know. No requirement depends on the answer yet.
5. **Should titles and authors also appear on the holds and fines lists?** Intent, open question 4. The requester does not know. Holds already carry a `work_id`. Fines reach a work only through their loan and copy. Out of scope until decided.
