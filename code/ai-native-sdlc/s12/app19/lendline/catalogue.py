"""Client for the legacy catalogue, which owns titles and authors. Read docs/policies/catalogue.md first."""
import json
import logging
import time
from http.client import HTTPException
from urllib.request import Request, urlopen

log = logging.getLogger("lendline.catalogue")
MAX_BATCH = 50


class CatalogueDown(Exception):
    pass


class Catalogue:
    def __init__(self, base_url="http://catalogue.internal:8800", keep_seconds=21600, timeout=2):
        self.base_url, self.keep_seconds, self.timeout = base_url, keep_seconds, timeout
        self._known = {}                        # work id -> (when it was fetched, record)

    def lookup(self, work_id):
        """{"work_id", "title", "author"} for one work, or None if the catalogue doesn't know it."""
        return self.lookup_many([work_id]).get(work_id)

    def lookup_many(self, work_ids):
        """A dict of work id to record, in at most one request. Unknown ids are left out."""
        if len(work_ids) > MAX_BATCH:
            raise ValueError(f"at most {MAX_BATCH} work ids a request")
        now = time.time()
        found = {w: self._known[w][1] for w in work_ids
                 if w in self._known and now - self._known[w][0] < self.keep_seconds}
        missing = sorted(set(work_ids) - set(found))
        if missing:
            fresh = self._fetch(missing)
            self._known.update({w: (now, record) for w, record in fresh.items()})
            found.update(fresh)
        return found

    def _fetch(self, work_ids):
        try:
            with urlopen(Request(f"{self.base_url}/works?ids={','.join(work_ids)}"), timeout=self.timeout) as reply:
                return {r["work_id"]: r for r in json.load(reply)}
        except (OSError, HTTPException, ValueError) as error:
            log.warning("catalogue: no answer for %d works (%s)", len(work_ids), type(error).__name__)
            raise CatalogueDown(str(error)) from error
