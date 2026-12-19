# Spec: Which titles need more copies

Status: draft

`GET /reports/demand` is a read-only report for deciding which titles to buy more copies of. A "title" is one
`work_id`.

Open questions 1 to 3 must be answered before the build is complete: they decide the numbers and who sees them. The
examples below avoid them. In the examples, "a copy" is one with status `available`, "a waiting hold" is one with
status `waiting`, the catalogue is up and knows the work id unless said otherwise, and "staff" is a request with a
staff identity.

## Requirements

### R1. What each entry shows
Each entry has exactly `work_id` (the title's id), `title` (its name, from the catalogue), `waiting` (holds on it that
are waiting), `copies` (copies the library has) and `buy` (how many more copies to get).
Source: ticket (Interface); intent, "What they want"
Example: given title `w1` with 4 waiting holds and 1 copy, when staff request the report, then the entry for `w1` is
`{"work_id": "w1", "title": "<the catalogue's name for w1>", "waiting": 4, "copies": 1, "buy": 1}`.

### R2. Closed holds are not waiting
A hold that is cancelled, collected or expired is not counted in `waiting`. (Ready holds: open question 2.)
Source: intent, "What they want" (holds that "are waiting")
Example: given `w1` with no copies, 2 waiting holds and 1 cancelled hold, when staff request the report, then `w1`
has `waiting: 2`.

### R3. Missing copies do not count
A copy with status `missing` is not counted in `copies`, in `buy`, in whether the title is listed or in the order.
Source: intent, "Rules and limits"
Example: given `w1` with 4 waiting holds, 1 copy and 1 missing copy, when staff request the report, then `w1` has
`copies: 1` and `buy: 1`.

### R4. How many more copies to get
The target is the smallest number of copies that gives at most 3 waiting people per copy (`waiting` divided by 3,
rounded up), and `buy` is the target minus `copies`. It is not `waiting` minus `copies`.
Source: intent, "Rules and limits"
Example: given `w1` with 7 waiting holds and 1 copy, when staff request the report, then `w1` has `buy: 2` (target
3), not 6.

### R5. Which titles are listed
A title that has copies is listed only when more than 3 people are waiting per copy (`waiting` greater than 3 ×
`copies`). A title that needs no more copies is left out.
Source: intent, "Rules and limits"
Example: given `w1` with 6 waiting holds and 2 copies, and `w2` with 7 waiting holds and 2 copies, when staff request
the report, then `w2` is listed with `buy: 1` and `w1` is not listed.

### R6. Titles with no copies
A title with at least one person waiting and no copies is always listed, including one whose only copies are missing.
Source: intent, "Rules and limits"
Example: given `w1` with 1 waiting hold and no copy records, and `w2` with 1 waiting hold and 1 missing copy, when
staff request the report, then both are listed with `copies: 0` and `buy: 1`.

### R7. Order
Titles with no copies come first. The rest follow from the most waiting people per copy to the fewest. The order
holds across pages.
Source: intent, "Rules and limits"; docs/policies/api.md rule 5 (pages)
Example: given `w1` with 10 waiting holds and 2 copies (5 per copy), `w2` with 7 waiting holds and 1 copy (7 per
copy) and `w3` with 1 waiting hold and no copies, when staff request the report, then the order is `w3`, `w2`, `w1`.

### R8. Pages
The response is `{"items": [...], "next": <cursor or null>}` with at most 50 entries in `items`, and
`?after=<cursor>` returns the entries that follow. `next` is `null` on the last page.
Source: docs/policies/api.md rule 5
Example: given 51 titles that each have 1 waiting hold and no copies, when staff request the report and then request
it again with `after` set to the returned `next`, then the first response has 50 entries, the second has the 1 other
title and `next: null`.

### R9. A malformed cursor is refused
An `after` value that is not a cursor the report could have issued gets 400, in the standard error body
`{"error": {"code": "...", "message": "..."}}` raised through `errors.Problem`.
Source: docs/policies/api.md rules 1 and 2
Example: given any library data, when staff request `/reports/demand?after=not-a-cursor`, then the status is 400 and
the body has `error.code` and `error.message`.

### R10. Signing in is required
A request with no signed-in caller gets 403 in the standard error body. A signed-in caller who turns out not to be
allowed (open question 3) also gets 403.
Source: docs/policies/api.md rules 1 and 2; intent, open question 3 (both choices need a signed-in caller)
Example: given a title that needs copies, when the report is requested with no member or staff identity, then the
status is 403 and the body has no `items`.

### R11. No member information
The response carries nothing about any member: no member id, name, email, card number or hold id.
Source: intent, "Who it affects"; docs/policies/privacy.md rule 1
Example: given `w1` with 4 waiting holds from 4 members and no copies, when staff request the report, then the entry
for `w1` has only the five fields of R1.

### R12. Nothing identifying in the logs
The report never writes a member's name, email or card number to the application log, and never writes a title,
author or work id next to a member id in the application log or the audit log.
Source: docs/policies/privacy.md rules 2 and 3
Example: given waiting holds on `w1`, when the report is requested and the application log is captured, then no line
has a member's name, email or card number, or has a member id together with `w1` or its title.

### R13. Catalogue requests
Names are fetched with `lookup_many`, never with `lookup` in a loop, with at most 50 work ids in one request and each
work id at most once per report request.
Source: docs/policies/catalogue.md rules 1 and 2
Example: given 2 listed titles `w1` and `w2`, when staff request the report once, then the catalogue receives one
request, holding `w1` and `w2` once each.

### R14. The catalogue is down
The report still answers 200 with all its other data, `title` is `null`, and the lookup is not retried.
Source: docs/policies/catalogue.md rule 3
Example: given `w1` with 4 waiting holds and 1 copy, and the catalogue down, when staff request the report, then the
status is 200, `w1` has `title: null`, `waiting: 4`, `copies: 1`, `buy: 1`, and the catalogue received one request.

### R15. Read only
Requesting the report changes no holds, copies or loans, sends no message and writes no audit entry.
Source: intent, "What they want" (read-only) and "Out of scope"; docs/policies/audit.md rule 1 (only changes are
audited)
Example: given titles that need copies, when staff request the report, then the `holds`, `copies`, `loans`, `outbox`
and `audit_log` tables are the same as before.

## Design notes

- **New business module (for example `lendline/reports.py`).** The report spans holds and copies, so it fits neither
  module alone. It counts per `work_id`, applies R2 to R7, takes one page, then asks the catalogue for that page's
  names only. Like other business modules it does not import `app` or `web`.
- **`lendline/app.py`.** A thin handler and the `GET /reports/demand` route: check the caller, read the cursor, call
  the report.
- **Paging.** The existing `page()` and `after()` helpers assume each item has a numeric `id` and that results are in
  id order. Report entries have neither, so the report needs its own cursor that follows the order of R7. The ticket
  says the endpoint returns "a list"; the API policy fixes the shape of a list (R8), so the entries are in `items`,
  not in a bare array.
- **Catalogue.** `lendline/catalogue.py` needs no change. Its `lookup_many` raises `CatalogueDown`, which the report
  has to catch (R14); otherwise the request fails with 500. An empty page needs no lookup.
- **Data.** Read from `holds` (`work_id`, `status`) and `copies` (`work_id`, `status`). A title can have holds and no
  copy rows, so counting must not start from `copies` alone (R6). Copy statuses are `available`, `on_loan`,
  `on_hold_shelf` and `missing`; hold statuses are `waiting`, `ready`, `collected`, `cancelled` and `expired`.
  No new data is needed if the numbers are live (open question 4). A daily run would need stored results and a job
  under `POST /jobs/<name>`; the code has no job routes yet.
- **Tests.** A new test file for the examples above. `tests/conftest.py` can already set up copies and holds and
  switch the fake catalogue off; a `missing` copy has to be set directly in the database.

## Out of scope

The ticket mentions none of these. The intent asks for the requester to confirm each:

- Placing orders for copies, with a supplier or the catalogue.
- Changing holds, copies or loans.
- Sending anything to members.

## Open questions

1. Do copies on loan count as copies the library has? Do copies on the hold shelf count? (The requester does not
   know.) This changes `copies`, `buy`, which titles are listed and the order.
2. Do holds that are `ready`, with a copy on the hold shelf, count as waiting? (The requester does not know.) Decide
   it together with question 1: counting the shelf copy but not its hold, or the reverse, shifts the numbers.
3. Who may read the report: library staff only, or any signed-in member too? (The requester does not know.) With few
   holds on a title, the counts say something about other members' borrowing interests, though not who they are.
4. How up to date must the numbers be: live at the time of the request, or from the last daily run? (The requester
   does not know.)
5. How many titles could the report have at most? (The requester does not know.) Splitting into pages is settled by
   the API policy (R8); the size still matters for how fast the report must be.
6. In what order do titles with no copies come among themselves, and titles with the same number waiting per copy?
   The intent does not say. Whatever is chosen must be stable, so that paging neither repeats nor skips a title while
   the data is unchanged.
7. What should `title` be when the catalogue is up but does not know the work id? The catalogue policy covers only an
   outage.
8. May data change between two page requests move a title so that it is repeated or missed, or must paging show one
   fixed snapshot?

## Answers from the requester

1. Question: Do copies on loan count as copies the library has? Do copies on the hold shelf count? (The requester does not know.) This changes `copies`, `buy`, which titles are listed and the order.
   Answer: I don't know whether copies on loan or copies on the hold shelf count as copies we have.
2. Question: Do holds that are `ready`, with a copy on the hold shelf, count as waiting? (The requester does not know.) Decide it together with question 1: counting the shelf copy but not its hold, or the reverse, shifts the numbers.
   Answer: I don't know whether holds that are ready count as waiting.
3. Question: Who may read the report: library staff only, or any signed-in member too? (The requester does not know.) With few holds on a title, the counts say something about other members' borrowing interests, though not who they are.
   Answer: I don't know who may read the report.
4. Question: How up to date must the numbers be: live at the time of the request, or from the last daily run? (The requester does not know.)
   Answer: I don't know whether the numbers are live at the time of the request or taken from the last daily run.
5. Question: How many titles could the report have at most? (The requester does not know.) Splitting into pages is settled by the API policy (R8); the size still matters for how fast the report must be.
   Answer: I don't know how many titles the report could have at most.
6. Question: In what order do titles with no copies come among themselves, and titles with the same number waiting per copy? The intent does not say. Whatever is chosen must be stable, so that paging neither repeats nor skips a title while the data is unchanged.
   Answer: Titles with no copies come first, then titles with the most people waiting per copy; I don't know how titles with no copies are ordered among themselves or how ties are broken.
7. Question: What should `title` be when the catalogue is up but does not know the work id? The catalogue policy covers only an outage.
   Answer: I don't know what the title should be when the catalogue is up but doesn't know the work id.
8. Question: May data change between two page requests move a title so that it is repeated or missed, or must paging show one fixed snapshot?
   Answer: I don't know whether data may change between two page requests or whether paging must show one fixed snapshot.
