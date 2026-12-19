# Intent: Expire holds nobody collects

Status: draft

## Problem

When a copy comes back and a member has a hold on that title, the copy is set aside on the hold shelf for that
member and the member is told it's ready. If the member never comes to collect it, nothing ever ends that hold.
The copy stays on the shelf, reserved for someone who isn't coming, so nobody else can borrow it and the next
person waiting for the title never gets it. Today the only ways a ready hold ends are the member collecting it or
cancelling it.

The library has a setting for how long a ready hold is kept (seven days by default), and the member is told that
number, but nothing enforces it.

## Who it affects

- Library staff at the desk, who see copies sitting on the hold shelf for people who don't come.
- Members who are next in line for a title and are kept waiting behind a hold that will never be collected.
- Members who have a ready hold and could lose it if it expires. They need to know when it has happened.

## What they want

- Holds that nobody picks up stop blocking the copy. Once a hold has expired, its copy is free again.
- A way to run this as a job: a `POST /jobs/expire-holds` call that answers with how many holds it expired,
  as `{"expired": <number>}`.

## Rules and limits

- Only holds that nobody has picked up are expired. Holds that are collected or cancelled are left alone.
- The job returns the number of holds it expired.
- A ready hold is kept for seven days that the library is open. Days the library is closed don't count. The day the
  hold became ready doesn't count; the seven open days start on the next day the library is open.
- When an expired hold frees its copy and another member is waiting for that title, the copy goes to that member,
  who gets their own full seven open days. If nobody is waiting, the copy becomes available again.
- The member is told when their hold has expired.

Nothing else has been stated yet. Open questions below cover the rest.

## Out of scope

Not mentioned in the ticket, so not assumed here until the requester confirms:

- Changes to how holds are placed, how many a member can have, or how they are cancelled.
- Changes to loans, fines, or the catalogue.
- Changing the time the daily job runs.

## Open questions

Still to decide. The requester said they don't know the answers to these, so they stay open for whoever writes the spec.

1. When the seven open days are over, on which day does the hold expire: the next calendar day, or the next day the
   library is open? The requester said "the day after that" without saying which. (Requester: "I don't know".)
2. Who may run the job? Only the daily scheduled run, or staff too, by calling the endpoint? (Requester: "I don't know".)
3. After a hold has expired, does the member still see it in their list of holds, or does it disappear? (Requester:
   "I don't know".)
