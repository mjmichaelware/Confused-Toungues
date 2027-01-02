"""Serve the book to this device only: python3 -m src.serve.server. Other devices on the same network cannot reach it."""

import gzip
import http.server
import os
import sys
import threading
import traceback
import urllib.parse

from src.data.store import connect
from src.serve import routes

HOST, PORT = "127.0.0.1", 8766
LONGEST = 2000  # letters in an address; nobody types more
GUARD = {"Content-Security-Policy": "default-src 'self'; img-src 'self' data: blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
         "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cross-Origin-Resource-Policy": "same-origin"}


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 30
    held = threading.local()

    def do_GET(self):
        if not self._from_here():
            return self._send(403, "text/plain; charset=utf-8", b"This book answers only the device it runs on.")
        where = urllib.parse.urlsplit(self.path)
        if len(self.path) > LONGEST:
            return self._send(414, "text/plain; charset=utf-8", b"That address is too long.")
        asked = dict(urllib.parse.parse_qsl(where.query))
        if not hasattr(self.held, "db"):
            self.held.db = connect(readonly=True)
        try:
            found = routes.answer(self.held.db, urllib.parse.unquote(where.path), asked)
        except Exception:  # one broken page must not leave the browser waiting
            traceback.print_exc()
            found = 500, "application/json; charset=utf-8", routes.as_json({"problem": "This page broke. The fault is in the program, not in what you typed."})
        return self._send(*found)

    do_HEAD = do_GET

    def _from_here(self):
        """A page on the open web can ask the browser to call this address under another name. Only our own names are answered."""
        name = self.headers.get("Host", "").rsplit(":", 1)[0]
        return name in ("127.0.0.1", "localhost") and self.client_address[0] == HOST and self.headers.get("Sec-Fetch-Site", "none") in ("none", "same-origin")

    def _send(self, status, kind, body):
        small = len(body) > 1500 and "gzip" in self.headers.get("Accept-Encoding", "") and "font" not in kind
        if small:
            body = gzip.compress(body, 5)
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        if small:
            self.send_header("Content-Encoding", "gzip")
        for name, value in GUARD.items():
            self.send_header(name, value)
        self.end_headers()
        if self.command != "HEAD":
            try:
                self.wfile.write(body)
            except ConnectionError:  # the person left the page before it came
                self.close_connection = True

    def finish(self):
        """Each connection has its own thread and its own open book. Close both."""
        super().finish()
        if hasattr(self.held, "db"):
            self.held.db.close()
            del self.held.db

    def log_message(self, *_):
        """What you look up is not written down."""


def make(port=PORT):
    """A server that is listening but not yet answering. Port 0 picks a free one."""
    connect(readonly=True).close()
    return http.server.ThreadingHTTPServer((HOST, port), Handler)


def main():
    port = int(os.environ.get("HEBREW_BOOK_PORT", PORT))
    try:
        server = make(port)
    except OSError:
        print(f"Port {port} is already in use. The book may already be open at http://{HOST}:{port}")
        return 1
    print(f"The book is open at http://{HOST}:{port}  Press Ctrl and C to close it.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Closed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
