"""A very small HTTP layer: routing, JSON, a WSGI adapter and an in-process client for tests."""
import json
import re
from dataclasses import dataclass, field
from http import HTTPStatus
from urllib.parse import parse_qsl, urlencode

from .errors import bad_request


@dataclass
class Request:
    method: str
    path: str
    query: dict = field(default_factory=dict)
    headers: dict = field(default_factory=dict)
    body: bytes = b""

    def json(self):
        if not self.body:
            return {}
        try:
            data = json.loads(self.body)
        except ValueError:
            raise bad_request("The body isn't valid JSON.")
        if not isinstance(data, dict):
            raise bad_request("The body must be a JSON object.")
        return data


@dataclass
class Response:
    status: int = 200
    data: object = None
    text: str | None = None                     # for anything that isn't JSON
    content_type: str = "application/json"

    def payload(self):
        return (self.text if self.text is not None else json.dumps(self.data)).encode()


class Router:
    def __init__(self):
        self.routes = []

    def add(self, method, pattern, handler):
        """Pattern segments in braces are integers: /loans/{id}/return."""
        regex = re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>\\d+)", pattern) + "$")
        self.routes.append((method, regex, handler))

    def match(self, method, path):
        """Returns (handler, params), or (None, whether the path exists with another method)."""
        seen = False
        for m, regex, handler in self.routes:
            found = regex.match(path)
            if found:
                seen = True
                if m == method:
                    return handler, {k: int(v) for k, v in found.groupdict().items()}
        return None, seen


def wsgi(handle):
    def application(environ, start_response):
        length = int(environ.get("CONTENT_LENGTH") or 0)
        headers = {k[5:].replace("_", "-").lower(): v for k, v in environ.items() if k.startswith("HTTP_")}
        request = Request(environ["REQUEST_METHOD"], environ["PATH_INFO"],
                          dict(parse_qsl(environ.get("QUERY_STRING", ""))), headers,
                          environ["wsgi.input"].read(length) if length else b"")
        response = handle(request)
        start_response(f"{response.status} {HTTPStatus(response.status).phrase}",
                       [("Content-Type", response.content_type)])
        return [response.payload()]
    return application


class Client:
    """Calls the app in process. `client.get("/loans/1", member=3)` or `client.post(..., staff="s1")`."""

    def __init__(self, app):
        self.app = app

    def call(self, method, path, body=None, member=None, staff=None, **query):
        path, _, inline = path.partition("?")
        query = {**dict(parse_qsl(inline)), **dict(parse_qsl(urlencode(query)))}
        headers = {}
        if member is not None:
            headers["x-member-id"] = str(member)
        if staff is not None:
            headers["x-staff-id"] = str(staff)
        raw = b"" if body is None else json.dumps(body).encode()
        return self.app.handle(Request(method, path, query, headers, raw))

    def get(self, path, **kw):
        return self.call("GET", path, **kw)

    def post(self, path, body=None, **kw):
        return self.call("POST", path, body, **kw)

    def delete(self, path, **kw):
        return self.call("DELETE", path, **kw)
