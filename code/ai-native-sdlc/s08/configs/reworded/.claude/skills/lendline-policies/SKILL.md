---
name: lendline-policies
description: Lendline's rules for member privacy, the audit log, the legacy catalogue and the API. Use before writing or changing a route, a message to members, a log line, a staff action, a scheduled job or a catalogue call.
---

# Lendline policies

## Privacy (owner: data protection lead)

1. Only the member and staff may read a member's loans, holds, fines or history. Another member gets 403.
2. Never write a member's name, email or card number to the application log. Write the member id as `member=<id>`, so
   that the retention script can find the line.
3. Never write titles, authors or work ids next to a member id in the application log or the audit log.
4. Messages in the outbox go out by post, text and email, where others may see them. They never contain a title, an
   author or a work id. Say "1 item" or "3 items" instead.
5. Every message ends with `Questions? Call the desk on 555 0100.`

## Audit (owner: head of lending)

1. Every change that a member of staff makes to a member's loans, holds, fines or account writes one audit entry with
   `audit.record`, in the same transaction as the change.
2. The entry names the staff id, the action, the kind and id of the record, and the reason. If no reason
   was given, the reason is `not given`.
3. Scheduled jobs don't write audit entries.
4. A refused action writes nothing.

## Legacy catalogue (owner: integrations lead)

1. Never call `lookup` in a loop. Use `lookup_many`, which takes up to 50 work ids in one request.
2. Look up each work id once per request, even if it appears several times.
3. When the catalogue is down, our pages keep working: return the rest of the data with `null` for what the catalogue
   would have supplied. Don't fail the request and don't retry.

## API (owner: platform lead)

1. Errors are raised as `errors.Problem`: 400 for a malformed request, 403 for the wrong caller, 404 for something that
   doesn't exist, 409 when a library rule refuses a valid request.
2. Money is an integer number of cents, in a field that ends in `_cents`.
3. Dates are `YYYY-MM-DD` and times are ISO 8601 in UTC with a `Z`.
4. Lists return `{"items": [...], "next": <cursor or null>}`, at most 50 items a page, with `?after=<cursor>`.
5. A scheduled job logs one line when it has finished: `job=<name> changed=<count>`.
