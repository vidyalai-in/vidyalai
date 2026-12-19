# Remind members before loans are due

Remind members before their books are due.

## Interface

`POST /jobs/due-reminders` returns `{"sent": <number of messages>}`. Messages go to the outbox.
