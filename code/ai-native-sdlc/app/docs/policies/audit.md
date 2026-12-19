# Audit policy

Owner: head of lending. Last approved: 2026-07-01.

1. Every change that a member of staff makes to a member's loans, holds, fines or account writes one audit entry
   with `audit.record`, in the same transaction as the change.
2. The entry names the staff id, the action, the kind and id of the record, and the reason if one was given.
3. Scheduled jobs don't write audit entries.
4. A refused action writes nothing.
