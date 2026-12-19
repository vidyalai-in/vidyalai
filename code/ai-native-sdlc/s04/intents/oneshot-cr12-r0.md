# Intent: Memberships that run out

Status: draft

## Problem

Today a membership never ends. The library records when a member joined, but nothing records when the membership
stops, and the application has no way to extend one. The ticket asks for memberships that run out after a year,
with staff able to extend them. The ticket does not say why the library wants this; see Open questions.

## Who it affects

- Members, whose membership will end and who will be able to see when it ends.
- Staff, who will need to extend memberships.
- Anyone who reads a member's record, which will now include the end date.

## What they want

- Each membership runs out a year after it starts, so membership is no longer open-ended.
- A member's record shows when the membership runs out. The ticket names this field `expires_on`. It is included
  when a member is read and when a member is added.
- Staff can extend a membership. Extending it gives back the member's record.

## Rules and limits

- Memberships run out after a year.
- Staff should be able to extend memberships.
- `expires_on` is included in `GET /members/{id}` and in `POST /members`.
- `POST /members/{id}/extend` returns the member.

## Out of scope

The ticket does not ask for any of the following, so they are not part of this work:

- Charging a fee for a membership or for extending one.
- Changes to the legacy catalogue, or to how titles and authors are looked up.

## Open questions

1. When a membership has run out, what can the member still do? Can they borrow, place holds, or see their loans
   and fines?
2. When does the year start: the day the member joins, or some other date?
3. Members who already exist: do they get an end date when this is introduced, and what is it?
4. What does an extension add? A year from the current end date, a year from the day of the extension, or something
   else? What happens if the membership has already run out when it is extended?
5. Can a member extend their own membership, or only staff? Is there a limit on how often or how far a membership
   can be extended?
6. When a member is added, does the request say when the membership runs out, or does the system always set it?
7. Should members be told before their membership runs out, or only once it has run out?
8. Why one year? The ticket gives no reason, and the answer may settle some of the questions above.
