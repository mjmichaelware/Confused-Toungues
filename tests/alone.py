"""The book as a program of its own, in a home made for one test, so it can be watched, stormed and killed."""

import contextlib
import http.client
import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from src.data import fetch

ROOT = Path(__file__).resolve().parents[1]


def free():
    """A port nobody uses"""
    with contextlib.closing(socket.socket()) as line:
        line.bind(("127.0.0.1", 0))
        return line.getsockname()[1]


class Alone:
    """A home with the real book in it and nobody's notes, and the server on it. around is added to its environment."""

    def __init__(self, around=None):
        self.room, self.port = tempfile.TemporaryDirectory(), free()
        self.home = Path(self.room.name) / "home"
        self.home.mkdir()
        for name in ("book.db", "links", "sources"):
            (self.home / name).symlink_to((fetch.home() / name).resolve())
        self.around = {k: v for k, v in os.environ.items() if not k.lower().endswith("_proxy")} | {
            "HEBREW_BOOK_HOME": str(self.home), "HEBREW_BOOK_MINE": str(self.home / "mine.db"), "HEBREW_BOOK_PORT": str(self.port), "PYTHONDONTWRITEBYTECODE": "1"} | (around or {})
        self.running, self.log = None, self.home / "server.log"

    def start(self, *program):
        """program is for a test that needs a server with something broken in it."""
        with open(self.log, "a", encoding="utf-8") as out:
            self.running = subprocess.Popen([sys.executable, *(program or ("-m", "src.serve.server"))], cwd=ROOT, env=self.around, stdin=subprocess.DEVNULL, stdout=out, stderr=out)
        until = time.monotonic() + 20
        while True:
            try:
                socket.create_connection(("127.0.0.1", self.port), 1).close()
                return self
            except OSError:
                if time.monotonic() > until or self.running.poll() is not None:
                    raise RuntimeError("The server did not start: " + self.log.read_text(encoding="utf-8")) from None
                time.sleep(.02)

    def kill(self):
        """The plug is pulled: nothing is said to the program first."""
        self.running.send_signal(signal.SIGKILL)
        self.running.wait()

    def close(self):
        if self.running and self.running.poll() is None:
            self.kill()
        self.room.cleanup()

    def run(self, *words, longest=60):
        """Another of its programs on the same home. What it said."""
        done = subprocess.run([sys.executable, *words], cwd=ROOT, env=self.around, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=longest, check=False)
        return done.stdout + done.stderr

    def ask(self, address, body=None, kind="application/json", longest=20, **heads):
        """(status, headers, body)"""
        line = http.client.HTTPConnection("127.0.0.1", self.port, timeout=longest)
        try:
            line.request("GET" if body is None else "POST", address, body if body is None or isinstance(body, bytes) else json.dumps(body).encode(), ({"Content-Type": kind} if body is not None else {}) | {k.replace("_", "-"): v for k, v in heads.items()})
            came = line.getresponse()
            return came.status, came.headers, came.read()
        finally:
            line.close()

    def read(self, address, body=None):
        status, _, text = self.ask(address, body)
        if status != 200:
            raise AssertionError((address, status, text[:200]))
        return json.loads(text)
