# Legacy catalogue policy

Owner: integrations lead. Last approved: 2026-06-22.

The catalogue is a 1998 system shared by eleven libraries. It allows 20 requests a second for all of them together.

1. Never call `lookup` in a loop. Use `lookup_many`, which takes up to 50 work ids in one request.
2. Look up each work id once per request, even if it appears on several loans.
3. When the catalogue is down, our pages keep working: return the rest of the data with `null` for what the
   catalogue would have supplied. Don't fail the request and don't retry.
