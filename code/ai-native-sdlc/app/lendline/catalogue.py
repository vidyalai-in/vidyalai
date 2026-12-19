"""Client for the legacy catalogue, which owns titles and authors. Read docs/policies/catalogue.md first."""
import json
from urllib.request import urlopen

MAX_BATCH = 50


class CatalogueDown(Exception):
    pass


class Catalogue:
    def __init__(self, base_url="http://catalogue.internal:8800"):
        self.base_url = base_url

    def lookup(self, work_id):
        """{"work_id", "title", "author"} for one work, or None if the catalogue doesn't know it."""
        return self.lookup_many([work_id]).get(work_id)

    def lookup_many(self, work_ids):
        """A dict of work id to record, in one request. Unknown ids are left out."""
        if len(work_ids) > MAX_BATCH:
            raise ValueError(f"at most {MAX_BATCH} work ids a request")
        try:
            with urlopen(f"{self.base_url}/works?ids={','.join(work_ids)}", timeout=2) as reply:
                return {r["work_id"]: r for r in json.load(reply)}
        except OSError as error:
            raise CatalogueDown(str(error)) from error
