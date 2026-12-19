# Intent: Which titles need more copies

Status: draft

## Problem

Staff who buy copies for the library can't see, in one place, which titles have more people waiting for them than the
library has copies. They have no way to tell which titles need more copies, or how many.

## Who it affects

Library staff who decide what to buy. Whether anyone else sees the report is an open question.

## What they want

A report that lists the titles that need more copies. For each title it shows:

- the title and its id in the catalogue,
- how many people are waiting for it,
- how many copies the library has,
- how many more copies to get, called "buy".

The list starts with the titles that have the most people waiting per copy. Titles with no copies come before all
others. The ticket describes this as one report that returns a list of those entries.

## Rules and limits

- A title is listed only when more than 3 people are waiting for it per copy. Titles at or below 3 per copy are left off.
- `buy` is the whole number of extra copies needed to get down to 3 or fewer people per copy. For example, 4 people
  waiting would need 2 copies.
- Missing copies don't count as copies.
- Holds placed more than 180 days before the report runs are ignored.
- As far as the requester knows, no title has its own numbers instead of 3 per copy and 180 days.

## Out of scope

- Designing or building the report, and writing its spec. This note says what is wanted; the spec comes after it is
  accepted.

## Open questions

- Do copies on loan count as copies? The requester doesn't know.
- Do holds whose copy is already on the hold shelf count as waiting? The requester doesn't know.
- Who may see the report: staff only, or members too? The requester doesn't know.
- Is the report a live figure at the moment it is asked for, or a figure taken once a day? The requester doesn't know.
- Should holds older than 180 days be closed, or left as they are? The requester doesn't know.
- Do new releases or special collections have their own numbers instead of 3 per copy and 180 days? The requester
  doesn't know.
