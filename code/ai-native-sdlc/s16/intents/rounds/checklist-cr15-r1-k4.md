# Intent: Lend equipment

Status: draft

## Problem

The library lends books. The loans service only records copies of books today: each copy is tied to a title in the
legacy catalogue, and nothing else can be recorded as a copy. The library also wants to lend laptops and other
equipment, and right now the service has no way to record or lend them.

## Who it affects

- Members, who would borrow laptops and other equipment as well as books.
- Library staff, who can add equipment to the library.
- Possibly the team that runs the legacy catalogue, since it holds titles and authors and equipment may not fit
  that. This is an open question.

## What they want

- The library can lend laptops and other equipment, not only books.
- Each copy is either a book or equipment. When a copy is added, the person adding it says which kind it is.
- When a copy is looked up, its kind is part of what is shown.

The ticket gives no reason beyond the wish to lend laptops and other equipment as well as books.

## Rules and limits

- The library lends laptops and other equipment as well as books.
- Every copy is one of two kinds: a book or equipment.
- Equipment is lent for 3 days. Book loans are 21 days.
- Late equipment costs 500 cents a day. A late book costs 25 cents a day.
- A member who owes any amount at all cannot borrow equipment. This includes fines for books. For books, the
  block starts at 1000 cents owed.
- Equipment loans do not count toward the limit of 10 open loans, which applies to books.
- A member can have only one piece of equipment on loan at a time. Only equipment counts toward this limit. A book
  on loan does not.
- Nobody can place a hold on equipment. An attempt is refused.
- Members can borrow equipment. Staff can add equipment to the library.

Nothing else has been decided yet. See Open questions.

## Out of scope

Nothing has been ruled out yet. The ticket asks only for the two kinds above.

Building the change is not part of this intent. It is for a product owner to accept and for someone else to spec.

## Open questions

1. Does a piece of equipment need its own identifier, such as an asset or serial number? The catalogue only knows
   titles and authors. The requester doesn't know.
2. Must a member of staff take part in lending equipment, as they do for books? Members can borrow equipment. The
   requester doesn't know whether staff must still be involved.
3. When is a 3-day equipment loan due, if it is borrowed on a day the library is closed, or if the due day is itself
   a closed day? Is a return on the due day on time? The requester doesn't know.
4. What happens to equipment that is lost or broken, and is it still counted as on loan? The requester doesn't know.
5. Does a fine for equipment also stop a member borrowing books? The requester doesn't know.
6. Who is told when equipment is late, and what does the message say? The requester doesn't know.
7. Can staff make an exception to these rules, such as lending equipment to a member who owes money, or extending
   a 3-day loan? The requester doesn't know.
8. When a member is refused equipment, for a second piece or because they owe money, what are they told? The
   requester doesn't know.
