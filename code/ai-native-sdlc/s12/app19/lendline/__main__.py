import sys
from wsgiref.simple_server import make_server

from .app import create_app

if sys.argv[1:] == ["serve"]:
    with make_server("127.0.0.1", 8080, create_app("lendline.db")) as server:
        print("Lendline on http://127.0.0.1:8080")
        server.serve_forever()
else:
    sys.exit("usage: python -m lendline serve")
