"""Logging pass-through proxy in front of a local Ollama server (Part 15 lab).

Listens on a TCP port (for Claude Code on the host) and/or a Unix socket (bridged into the bwrap
sandbox that runs opencode), forwards every request to Ollama, streams the response back unchanged,
and appends one JSON line per request to a log: harness tag, path, model, status, duration, the
token usage Ollama reported, and which credential the client sent. Credentials are never logged:
the log records only whether the header was the expected dummy value.

    python c15_proxy.py --upstream 127.0.0.1:11435 --tcp 127.0.0.1:11436 --unix /path/ollama.sock \
        --log /path/proxy.jsonl --dummy local-dummy
"""

import argparse
import http.client
import json
import os
import socket
import socketserver
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailers",
       "transfer-encoding", "upgrade", "host", "content-length"}
_lock = threading.Lock()
ARGS = None


def cred_status(headers):
    out = {}
    for h in ("authorization", "x-api-key"):
        v = headers.get(h)
        if v is None:
            continue
        v = v.strip()
        if v.lower().startswith("bearer "):
            v = v[7:].strip()
        out[h] = "dummy" if v == ARGS.dummy else ("empty" if not v else f"OTHER(len={len(v)})")
    return out


def find_usage(obj, acc):
    """Pick token counts out of Anthropic- or OpenAI-format JSON (streamed or not)."""
    if isinstance(obj, dict):
        for k in ("input_tokens", "output_tokens", "prompt_tokens", "completion_tokens"):
            if isinstance(obj.get(k), int) and obj[k] > 0:
                acc[k] = max(acc.get(k, 0), obj[k])
        for v in obj.values():
            find_usage(v, acc)
    elif isinstance(obj, list):
        for v in obj:
            find_usage(v, acc)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _proxy(self):
        t0 = time.time()
        self._n = 0
        tag = open(ARGS.tag_file).read().strip() if os.path.exists(ARGS.tag_file) else ""
        n = int(self.headers.get("content-length") or 0)
        body = self.rfile.read(n) if n else b""
        model, params = None, {}
        try:
            j = json.loads(body) if body else {}
            model = j.get("model")
            # request settings only (never message content): what each harness asks the model for
            for k in ("max_tokens", "max_completion_tokens", "temperature", "top_p", "top_k", "thinking",
                      "output_config", "reasoning_effort", "think", "stream", "tool_choice", "context_management"):
                if k in j:
                    params[k] = j[k]
            if "tools" in j:
                params["n_tools"] = len(j["tools"])
                params["tools_chars"] = len(json.dumps(j["tools"]))
            if "system" in j:
                params["system_chars"] = len(json.dumps(j["system"]))
            if "messages" in j:
                params["n_messages"] = len(j["messages"])
        except (ValueError, AttributeError):
            pass
        up = http.client.HTTPConnection(*ARGS.upstream.split(":"), timeout=1800)
        hdrs = {k: v for k, v in self.headers.items() if k.lower() not in HOP}
        up.request(self.command, self.path, body=body or None, headers=hdrs)
        r = up.getresponse()
        self.send_response(r.status)
        for k, v in r.getheaders():
            if k.lower() not in HOP:
                self.send_header(k, v)
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        usage, buf, status = {}, b"", r.status
        while True:
            chunk = r.read1(65536)
            if not chunk:
                break
            nbytes = getattr(self, "_n", 0) + len(chunk)
            self._n = nbytes
            buf += chunk
            *lines, buf = buf.split(b"\n")
            for ln in lines:
                ln = ln.strip()
                if ln.startswith(b"data:"):
                    ln = ln[5:].strip()
                if ln.startswith(b"{"):
                    try:
                        find_usage(json.loads(ln), usage)
                    except ValueError:
                        pass
            try:
                self.wfile.write(b"%x\r\n%s\r\n" % (len(chunk), chunk))
                self.wfile.flush()
            except OSError:
                status = "client_gone"
                break
        if buf.strip().startswith(b"{"):
            try:
                find_usage(json.loads(buf), usage)
            except ValueError:
                pass
        if status != "client_gone":
            try:
                self.wfile.write(b"0\r\n\r\n")
                self.wfile.flush()
            except OSError:
                status = "client_gone"
        up.close()
        rec = dict(ts=time.strftime("%Y-%m-%dT%H:%M:%S"), tag=tag, via=self.server.via, method=self.command,
                   path=self.path, model=model, status=status, bytes=getattr(self, '_n', 0), dur_s=round(time.time() - t0, 2),
                   usage=usage, params=params, creds=cred_status(self.headers),
                   ua=(self.headers.get("user-agent") or "")[:60])
        with _lock, open(ARGS.log, "a") as f:
            f.write(json.dumps(rec) + "\n")

    do_GET = do_POST = do_HEAD = do_PUT = do_DELETE = _proxy


class UnixServer(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True

    def get_request(self):
        req, _ = super().get_request()
        return req, ("unix", 0)


def main():
    global ARGS
    p = argparse.ArgumentParser()
    p.add_argument("--upstream", default="127.0.0.1:11435")
    p.add_argument("--tcp")
    p.add_argument("--unix")
    p.add_argument("--log", required=True)
    p.add_argument("--tag-file", default="/dev/null/none")
    p.add_argument("--dummy", default="local-dummy")
    ARGS = p.parse_args()
    servers = []
    if ARGS.tcp:
        h, port = ARGS.tcp.split(":")
        s = ThreadingHTTPServer((h, int(port)), Handler)
        s.via = "tcp"
        servers.append(s)
    if ARGS.unix:
        if os.path.exists(ARGS.unix):
            os.unlink(ARGS.unix)
        s = UnixServer(ARGS.unix, Handler)
        s.via = "unix"
        servers.append(s)
    for s in servers[1:]:
        threading.Thread(target=s.serve_forever, daemon=True).start()
    print("proxy ready", flush=True)
    servers[0].serve_forever()


if __name__ == "__main__":
    main()
