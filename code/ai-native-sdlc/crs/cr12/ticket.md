# Memberships that run out

Memberships should run out after a year, and staff should be able to extend them.

## Interface

`GET /members/{id}` and `POST /members` include `expires_on`. `POST /members/{id}/extend` returns the member.
