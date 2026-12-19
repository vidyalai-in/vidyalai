import io
import json

from lendline.web import Request


def test_unknown_route_and_method(lib):
    assert lib.api.get("/nope", member=1).status == 404
    assert lib.api.delete("/loans", member=1).status == 405


def test_bad_json_is_a_400(lib):
    reply = lib.app.handle(Request("POST", "/members", {}, {"x-staff-id": "s1"}, b"{"))
    assert (reply.status, reply.data["error"]["code"]) == (400, "bad_request")


def test_signing_in_is_required(lib):
    assert lib.api.get("/members/1").status == 403


def test_wsgi_round_trip(lib):
    m, seen = lib.member(), {}
    body = lib.app({"REQUEST_METHOD": "GET", "PATH_INFO": f"/members/{m}", "QUERY_STRING": "",
                    "HTTP_X_STAFF_ID": "s1", "wsgi.input": io.BytesIO()},
                   lambda status, headers: seen.update(status=status))
    assert seen["status"] == "200 OK" and json.loads(b"".join(body))["id"] == m


def test_lists_are_paged(lib):
    m = lib.member()
    for i in range(3):
        lib.loan(m, work=f"w{i}")
    first = lib.api.get(f"/members/{m}/loans", member=m).data
    assert len(first["items"]) == 3 and first["next"] is None
    rest = lib.api.get(f"/members/{m}/loans", member=m, after=first["items"][0]["id"]).data
    assert len(rest["items"]) == 2
