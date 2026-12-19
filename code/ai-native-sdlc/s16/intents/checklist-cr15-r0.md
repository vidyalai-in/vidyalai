# Intent: Lend equipment

Status: draft

## Problem

The library lends books only. The loans service knows copies as copies of a title in the legacy catalogue: a copy
is created with a catalogue `work_id`, and the copy record does not say what kind of thing it is. The library also
lends laptops and other equipment, and staff have no way to put that equipment through the same system, so it
cannot be lent, tracked or returned there.

## Who it affects

- Members who want to borrow equipment as well as books.
- Staff at the desk, who add copies and lend and take back items.
- Anyone who reads a copy record and needs to know whether it is a book or a piece of equipment.

## What they want

- Equipment, such as laptops, can be lent, as well as books.
- A copy can be either a book or equipment, and the record says which.
- When a copy is added, the request says whether it is a book or equipment.
- When a copy is read, the answer includes whether it is a book or equipment.
- Equipment has its own lending rules, which differ from book rules (see below).

## Rules and limits

Stated by the requester:

- Each copy is either `book` or `equipment`.
- Copies that exist today, and any copy added without a kind, are books and stay books.
- The book rules stay exactly as they are today. Nothing about books changes.
- An equipment loan lasts 3 days.
- The late fee on equipment is 500 cents a day.
- A member can have only one piece of equipment out at a time.
- A member who owes anything at all cannot borrow equipment. (Books are blocked only once 1000 cents is owed.)
- Equipment loans do not count toward the ten-loan limit, so a member can have a book loan and an equipment loan
  open at the same time.
- Nobody can place a hold on equipment. A hold attempt is refused with 409.

## Out of scope

- Building the change. This document only records what is wanted; the spec and the code come later.
- Anything the requester has not raised.

## Open questions

The requester was asked these and does not know the answers. Each needs a decision from the product owner.

- How is a piece of equipment identified? Books have a title in the legacy catalogue. Does equipment have a record
  there, or does the library identify it some other way, such as an asset tag?
- Are there conditions on who may borrow equipment, such as age or a deposit? Owing money is the only condition
  named so far.
- Is there a limit on how many pieces of equipment the library lends out at once, across all members? "One piece at
  a time" is the only limit named so far, and it is per member.
- Timing: when does the 3-day loan start counting? If the due day is a closed day, when is it due? Do closed days
  count toward the 500-cent late fee?
- Failure: what happens when equipment is not returned, is lost, or comes back damaged? Is a charge made, and does
  it block the member?
- Messages: who is told when equipment is lent, due or overdue, and what does the message say? May it name the
  equipment, or only give a count?
- What happens when a loan or a new copy is sent twice, or fails halfway? Should the second attempt be refused, or
  is it enough that nothing gets recorded?
