# Intent: Pause a hold

Status: draft

## Problem

A member who places a hold on a title and then goes away cannot keep that place in the queue for a while. Today
the only thing they can do with a hold is cancel it, which closes it for good. The ticket asks for a way to pause
a hold while the member is away, so the hold is not lost.

The ticket gives no more reason than "while they're away".

## Who it affects

Members of the library who have holds and will be away for a period of time.

The ticket names only members. It does not say whether staff are affected or whether staff should be able to use
the pause. See Open questions.

## What they want

A member can pause one of their own holds by giving a date, up to which the hold is paused. The member gets the
hold back in response, so they can see its state after the pause.

## Rules and limits

- The pause is given as a date (year, month, day), which the ticket calls `until`.
- The response is the hold.

Nothing else has been stated by the requester. Everything else that has to be decided is under Open questions.

## Out of scope

The ticket asks only for the pause. It does not ask for changes to:

- cancelling a hold,
- how a returned copy is passed to the next hold,
- loans, fines, or the catalogue,
- messages sent to members.

Whether any of these must change to support a pause is for the spec to find out and for the product owner to
confirm (see Open questions).

## Open questions

1. Who may pause a hold: only the member who owns it, or staff too? If staff can, should it be recorded as a staff
   action?
2. What happens to a hold that is waiting when it is paused? Does it keep its place in the queue, and can a copy
   be offered to it while it is paused?
3. What happens to a hold that already has a copy ready on the shelf when it is paused? Does the time the copy is
   kept for the member stop while the hold is paused?
4. When the pause date passes, does the hold resume on its own? If so, what does the member see, and is anyone
   told?
5. What does "until" mean exactly? Is that date the last day of the pause or the first day back? Does a closed
   day of the library matter?
6. Is there a limit on the date: must it be in the future, or not more than a set length of time away?
7. Can a member change the date of a pause, or end a pause early? Can a second pause be placed on a hold that is
   already paused?
8. Can a paused hold still be cancelled? Can a hold that has already been collected, cancelled or expired be
   paused? What should be refused, and with what message?
9. Does a paused hold still count toward the member's limit on the number of holds, and toward the rule of one
   hold per title?
10. Should the member get a message when a pause starts or ends? Any message must not name a title or an author.
11. What should happen if the date given is not a valid date?
