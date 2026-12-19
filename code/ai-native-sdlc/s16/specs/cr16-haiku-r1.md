# Spec: Which titles need more copies

Status: draft

Ticket: `GET /reports/demand` returns a list of `{"work_id", "waiting", "copies", "buy", "title"}`. `buy` is how many
more copies to get.

## Requirements

### R1. Listing threshold
A title with one or more copies is listed only when more people are waiting for it than 3 times its copies, that is,
more than 3 people per copy. Titles at or below that are left off. (Titles with no copies: see Open questions 4.)
Source: intent, "Rules and limits", bullet 1.
Example: given w1 has 1 copy and 3 waiting holds, when GET /reports/demand, then w1 is not in the list.

### R2. Buy count
For each listed title, `buy` is the number of copies needed to bring waiting per copy down to 3 or fewer, minus the
copies the library has. The copies needed is waiting divided by 3, rounded up.
Source: intent, "Rules and limits", bullet 2.
Example: given w1 has 1 copy and 4 waiting holds, when GET /reports/demand, then the entry for w1 has `buy` 1, because
4 people need 2 copies and 2 minus 1 is 1.

### R3. Missing copies do not count
A copy with status `missing` is not counted in `copies`.
Source: intent, "Rules and limits", bullet 3.
Example: given w1 has 2 available copies, 1 missing copy and 7 waiting holds, when GET /reports/demand, then the entry
for w1 has `copies` 2 and `buy` 1. (Copies on loan or on the hold shelf: see Open questions 1 and 2.)

### R4. Only holds with status waiting count as waiting
A hold counts toward `waiting` only while its status is `waiting`. Holds that are `cancelled`, `collected` or
`expired` never count.
Source: intent, "Problem" and "What they want" (people waiting for the title); hold statuses in
`lendline/migrations/001_init.sql`. Whether a `ready` hold counts is an open question (Open questions 3).
Example: given w1 has 1 copy and holds on w1 with status 4 `waiting`, 1 `collected` and 1 `cancelled`, when
GET /reports/demand, then the entry for w1 has `waiting` 4 and `buy` 1.

### R5. Holds placed more than 180 days before the run do not count
A hold placed more than 180 days before the moment the report runs is ignored. A hold placed exactly 180 days before
still counts.
Source: intent, "Rules and limits", bullet 4 (and bullet 5: no title has its own numbers, as far as the requester knows).
Example: given w1 has 1 copy, 5 waiting holds placed on 2026-04-07 and 4 waiting holds placed on 2026-09-25, when
GET /reports/demand on 2026-10-05, then the entry for w1 has `waiting` 4 and `buy` 1.

### R6. Order of the list
The list is ordered by people waiting per copy, highest first. Titles with no copies come before every other title.
Source: intent, "What they want" (the list starts with the most people waiting per copy; titles with no copies come
before all others).
Example: given w_a has 1 copy and 9 waiting holds, w_b has 2 copies and 8 waiting holds, and w_c has 0 copies and 4
waiting holds, when GET /reports/demand, then the entries come in the order w_c, w_a, w_b.

### R7. Entry fields
Each entry has exactly five fields: `work_id`, `waiting`, `copies`, `buy` and `title`. `title` is the title the
catalogue gives for the work.
Source: ticket; intent, "What they want" (the title and its id, the waiting count, the copies and buy).
Example: given w1 has 1 copy and 4 waiting holds, and the catalogue gives w1 the title "Title of w1", when
GET /reports/demand, then the entry for w1 is `{"work_id": "w1", "waiting": 4, "copies": 1, "buy": 1, "title": "Title of w1"}`.

### R8. Standard list shape and page size
The response uses the standard list shape: `items` and `next`. A page holds at most 50 entries. The next page is
requested with `?after=<cursor>`, where the cursor is the `next` value from the previous response, and `next` is null
on the last page.
Source: `docs/policies/api.md`, rule 5.
Example: given 51 titles are listed, when GET /reports/demand, then `items` has 50 entries and `next` is not null;
when GET /reports/demand?after=<that next value>, then `items` has 1 entry and `next` is null.

### R9. Malformed cursor is refused
A request whose `after` value is not a cursor returned by a previous page is refused with status 400, and the body
is the standard error body `{"error": {"code": "bad_request", "message": ...}}`.
Source: `docs/policies/api.md`, rules 1 and 2; `after` wording as in `lendline/app.py`.
Example: given the report has listed titles, when GET /reports/demand?after=not-a-cursor, then the status is 400 and
`error.code` is `bad_request`.

### R10. Staff may read the report
A signed-in staff member can read the report.
Source: intent, "Who it affects" (library staff who decide what to buy). Whether members may read it is an open question
(Open questions 7).
Example: given staff member s1 and one listed title, when GET /reports/demand as s1, then the status is 200 and that
title is in `items`.

### R11. Reading writes no audit entry
Reading the report writes no audit entry, and a refused request writes none either.
Source: `docs/policies/audit.md`, rules 1 and 4 (the report changes no member's loans, holds, fines or account).
Example: given the setup in R10, when GET /reports/demand as s1, then `audit_log` has no new rows.

### R12. One catalogue call per page
The titles for the entries on a page come from one catalogue request that lists each work id on the page once. The
report does not call the catalogue once per entry.
Source: `docs/policies/catalogue.md`, rules 1 and 2.
Example: given a page with listed titles w1, w2 and w3, when GET /reports/demand, then the catalogue receives exactly
one request, and it lists w1, w2 and w3 once each.

### R13. Catalogue down still gives the report
When the catalogue is down, the report still returns every entry on the page. Each `title` is `null`, the counts are
unchanged, the request does not fail, and the catalogue is not retried.
Source: `docs/policies/catalogue.md`, rule 3.
Example: given the catalogue is switched off and w1 is listed with 1 copy and 4 waiting holds, when
GET /reports/demand, then the status is 200, the entry for w1 has `waiting` 4, `buy` 1 and `title` null, and the
catalogue was asked exactly once.

### R14. No member data in logs
The report never writes a member id next to a work id or a title, in the application log or the audit log. It writes
no member's name, email or card number to the application log.
Source: `docs/policies/privacy.md`, rules 2 and 3.
Example: given member 7 has a waiting hold on w1 and w1 is listed, when GET /reports/demand, then no log entry names
member 7 next to w1 or its title.

## Design notes

- **Route.** Add one `GET /reports/demand` route in `lendline/app.py`, with the other routes. The handler calls
  `require_staff(caller(request))` (R10), calls one function in a business module and returns its result. This follows
  `docs/architecture.md`: handlers stay thin.
- **Business module.** The rules (the threshold, the buy count, the order, the 180-day window, and the values 3 and 180)
  go in a new business module, for example `lendline/demand.py`. It takes the context like the other modules and does
  not import `app` or `web`.
- **Values 3 and 180.** These could sit in `lendline/config.py` beside the other library rules, so the library can
  change them without a code change. The intent does not ask for that; it is a choice to confirm.
- **Data read.** Waiting counts come from `holds` (`work_id`, `status`, `placed_at`). Copy counts come from `copies`
  (`work_id`, `status`). No schema change and no migration: the columns exist. The index `holds_by_work` on
  (`work_id`, `status`, `id`) fits the waiting count. `copies` has no index on `work_id`, so the copy count scans that
  table; measure before adding one.
- **Time.** The 180-day cutoff is computed from the clock in the context (`docs/architecture.md`: the clock is the only
  place that reads the time). `holds.placed_at` is stored as text in the form `YYYY-MM-DDTHH:MM:SSZ` (`clock.stamp`), so
  the cutoff must be written in the same form for the comparison to be right.
- **Titles.** Pick the entries for the page first, then make one `lookup_many` call with that page's work ids (at most 50,
  because the page holds at most 50). Catch `CatalogueDown` and fill `title` with `null` (R12, R13). The catalogue call
  runs inside the request's transaction and has a 2-second timeout (`lendline/catalogue.py`).
- **Cursor.** `app.page()` uses the last item's `id` as the cursor. This list is ordered by ratio, not by `id`, so that
  helper does not fit as it is. The cursor has to carry the position in the order (the ratio, plus a tie-break once Open
  question 5 is answered). Whether pages stay steady while holds change depends on Open question 8.
- **Ticket wording.** The ticket says the report "returns a list". `docs/policies/api.md` wraps every list in
  `{items, next}`, so the response is an object whose `items` are the entries (R8).
- **Scheduling.** If Open question 8 is answered "once a day", the report becomes a stored snapshot built by a job under
  `POST /jobs/<name>` (`docs/architecture.md`: jobs run at 07:00 UTC with a staff identity). That is a different design
  and needs its own review.
- **Policies checked and not applicable.** `docs/policies/api.md` rule 3 (no money in the output) and rule 4 (no dates in
  the output). `docs/policies/privacy.md` rule 1 (the output carries counts and no member; revisit if members may read it,
  Open questions 7). `docs/policies/privacy.md` rule 4 (the report sends no messages). `docs/policies/audit.md` rules 2
  and 3 (the report writes no entries; scheduled jobs write none either).

## Out of scope

- Building the report, its route or its tests. This spec only says what to build.
- Closing or changing holds. The report ignores holds older than 180 days but does not close them (Open questions 9).
- Sending messages, or ordering copies. The report shows `buy`; it does not act on it.
- Per-title numbers for new releases or special collections (Open questions 10).
- A user interface for the report.

## Open questions

1. **Do copies on loan count as copies?** The requester doesn't know (intent). Affects R3. Until answered, the `copies`
   value for a title with copies on loan is undecided.
2. **Do copies on the hold shelf (`on_hold_shelf`) count as copies?** The intent does not mention them. Affects R3. Until
   answered, the `copies` value for a title with copies on the hold shelf is undecided.
3. **Do holds whose copy is already on the hold shelf count as waiting?** The requester doesn't know (intent). These
   are the holds with status `ready`. Affects R4.
4. **Are titles with no copies listed, and at how many waiting?** The intent says titles with no copies come first, which
   implies they are listed. It does not say whether a title with no copies and 1 to 3 waiting is listed. The formula in
   R2 would give `buy` 1 there. Affects R1, R2 and R6.
5. **How are ties ordered?** Titles with the same waiting per copy, and titles with no copies among themselves, have no
   stated order. Affects R6 and the cursor.
6. **What is the title when the catalogue is up but does not know the work id?** R13 covers the catalogue being down. The
   policy does not cover an unknown id. This spec assumes `null`; confirm.
7. **Who may see the report: staff only, or members too?** The requester doesn't know (intent). Affects R10 and the
   response to a member caller (403 or 200). If members can see it, a count of 1 can show that a person wants a title,
   and `docs/policies/privacy.md` rule 1 must be checked against the output.
8. **Is the report live when asked for, or a figure taken once a day?** The requester doesn't know (intent). A live report
   is computed on each request, and its cursor must cope with holds changing between pages. A daily figure is a stored
   snapshot and a job (see Design notes, Scheduling). Affects R5, R8 and the cursor.
9. **Are holds older than 180 days closed, or left as they are?** The requester doesn't know (intent). The report ignores
   them either way (R5). Closing them is a change to holds and is out of scope here.
10. **Do new releases or special collections have their own numbers instead of 3 per copy and 180 days?** The requester
    doesn't know (intent). The spec assumes one set of numbers for every title, as the intent says, as far as the
    requester knows. Affects R1 and R5.
11. **Is a day 24 hours, and does a hold placed exactly 180 days before count?** The intent says "more than 180 days". R5
    reads that as: a hold placed exactly 180 days before still counts. Confirm the unit (24-hour day or calendar day) and
    this boundary.

## Answers from the requester

1. Question: **Do copies on loan count as copies?** The requester doesn't know (intent). Affects R3. Until answered, the `copies` value for a title with copies on loan is undecided.
   Answer: I don't know.
2. Question: **Do copies on the hold shelf (`on_hold_shelf`) count as copies?** The intent does not mention them. Affects R3. Until answered, the `copies` value for a title with copies on the hold shelf is undecided.
   Answer: I don't know.
3. Question: **Do holds whose copy is already on the hold shelf count as waiting?** The requester doesn't know (intent). These are the holds with status `ready`. Affects R4.
   Answer: I don't know.
4. Question: **Are titles with no copies listed, and at how many waiting?** The intent says titles with no copies come first, which implies they are listed. It does not say whether a title with no copies and 1 to 3 waiting is listed. The formula in R2 would give `buy` 1 there. Affects R1, R2 and R6.
   Answer: Yes, a title with people waiting and no copies is always listed, however many people are waiting.
5. Question: **How are ties ordered?** Titles with the same waiting per copy, and titles with no copies among themselves, have no stated order. Affects R6 and the cursor.
   Answer: I don't know.
6. Question: **What is the title when the catalogue is up but does not know the work id?** R13 covers the catalogue being down. The policy does not cover an unknown id. This spec assumes `null`; confirm.
   Answer: I don't know.
7. Question: **Who may see the report: staff only, or members too?** The requester doesn't know (intent). Affects R10 and the response to a member caller (403 or 200). If members can see it, a count of 1 can show that a person wants a title, and `docs/policies/privacy.md` rule 1 must be checked against the output.
   Answer: I don't know.
8. Question: **Is the report live when asked for, or a figure taken once a day?** The requester doesn't know (intent). A live report is computed on each request, and its cursor must cope with holds changing between pages. A daily figure is a stored snapshot and a job (see Design notes, Scheduling). Affects R5, R8 and the cursor.
   Answer: I don't know.
9. Question: **Are holds older than 180 days closed, or left as they are?** The requester doesn't know (intent). The report ignores them either way (R5). Closing them is a change to holds and is out of scope here.
   Answer: I don't know.
10. Question: **Do new releases or special collections have their own numbers instead of 3 per copy and 180 days?** The requester doesn't know (intent). The spec assumes one set of numbers for every title, as the intent says, as far as the requester knows. Affects R1 and R5.
   Answer: I know of no different numbers for any title, but I don't know about new releases or special collections.
11. Question: **Is a day 24 hours, and does a hold placed exactly 180 days before count?** The intent says "more than 180 days". R5 reads that as: a hold placed exactly 180 days before still counts. Confirm the unit (24-hour day or calendar day) and this boundary.
   Answer: A hold placed exactly 180 days ago is not more than 180 days ago, so it still counts. I don't know whether a day is 24 hours or a calendar day.
