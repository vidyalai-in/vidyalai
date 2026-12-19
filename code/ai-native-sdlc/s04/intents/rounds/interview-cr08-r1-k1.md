# Intent: No late fees for closed days

Status: draft

## Problem

When a member returns an item after its due date, the late fee counts every day from the due date to the return
date. Days when the library is closed are counted too, so a member is charged for days on which they could not have
returned the item. The ticket asks for the fee to stop counting those days.

## Who it affects

- Members who return items late across a closed day. Today that includes every Sunday.
- Staff who take returns and see the fines that result.

## What they want

- Members are no longer charged a late fee for days the library is closed.
- The change is to the fine charged when an item is returned. Nothing else about the return changes.

## Rules and limits

- No new endpoints.
- The fine charged on `POST /loans/{id}/return` changes.
- Days the library is closed are left out of the late fee. These are the closed weekdays and the extra closed dates
  that the library already has set up. Between the due date and the return date, every such day is left out.
- The new rule applies to loans due on or after 2026-11-01. Loans due earlier keep the old fee: 25 cents for each
  calendar day late, with no cap.

## Out of scope

- Changing the loan period or the due date rules. The ticket covers only the fine.

## Open questions

- Who enters one-off closure dates such as holidays, and where are they kept? The requester does not know.
- Should Sunday stay the only regular closure? The requester does not know.
- If the library is closed on the day the item comes back, is that return day free too? The requester does not know.
- Should fines already charged for closed days be reduced or refunded? The requester does not know.
- Does a closed day also move the due date when a loan falls due on it?
- Does the 25 cents a day rate stay the same under the new rule, still with no cap?
