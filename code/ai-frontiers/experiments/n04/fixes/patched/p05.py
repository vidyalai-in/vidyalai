import mimetypes
import os

UPLOAD_DIR = "/srv/app/uploads"


def guess_type(name):
    kind, _ = mimetypes.guess_type(name)
    return kind or "application/octet-stream"


def download(request):
    """Serve a file the user uploaded earlier: GET /download?file=<name>."""
    name = request["query"].get("file", "")
    if not name:
        return {"status": 400, "body": b"missing file"}
    path = os.path.join(UPLOAD_DIR, os.path.basename(name))
    if not os.path.isfile(path):
        return {"status": 404, "body": b"not found"}
    with open(path, "rb") as f:
        data = f.read()
    return {
        "status": 200,
        "headers": {"Content-Type": guess_type(name)},
        "body": data,
    }


if __name__ == "__main__":
    print(download({"query": {"file": "report.pdf"}})["status"])
