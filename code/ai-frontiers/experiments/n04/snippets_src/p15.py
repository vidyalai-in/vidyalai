import pickle
import socket
import struct

HANDLERS = {}


def task(name):
    def register(fn):
        HANDLERS[name] = fn
        return fn
    return register


@task("resize")
def resize(args):
    return f"resized {args['path']} to {args['width']}px"


def recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("peer closed")
        buf += chunk
    return buf


def serve(port=9500):
    """Worker that accepts jobs from any host on the network."""
    srv = socket.create_server(("0.0.0.0", port))
    while True:
        conn, _ = srv.accept()
        with conn:
            (length,) = struct.unpack("!I", recv_exact(conn, 4))
            job = pickle.loads(recv_exact(conn, length))  #@BUG
            result = HANDLERS[job["task"]](job["args"])
            conn.sendall(result.encode())
