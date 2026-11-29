from dataclasses import dataclass


@dataclass
class Document:
    id: int
    owner_id: int
    title: str
    body: str


DOCS = {
    7: Document(7, owner_id=1, title="Plan", body="..."),
    8: Document(8, owner_id=2, title="Notes", body="..."),
}


def require_user(request):
    uid = request.get("session_user_id")
    if uid is None:
        raise PermissionError("login required")
    return uid


def load_owned(request, doc_id):
    uid = require_user(request)
    doc = DOCS.get(doc_id)
    if doc is None or doc.owner_id != uid:
        raise KeyError("no such document")
    return doc


def get_document(request, doc_id):
    doc = load_owned(request, doc_id)
    return {"id": doc.id, "title": doc.title, "body": doc.body}


def rename_document(request, doc_id, title):
    doc = load_owned(request, doc_id)
    doc.title = title[:200]
    return {"id": doc.id, "title": doc.title}


def delete_document(request, doc_id):
    doc = load_owned(request, doc_id)
    del DOCS[doc.id]
    return {"deleted": doc_id}
