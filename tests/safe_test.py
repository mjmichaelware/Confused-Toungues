"""Atom Q-18: the book is not a door into the phone. Another device, an odd path and a huge request are all turned away, and the book goes on answering."""

import random
import socket
import time
import unittest

from src.serve import server
from tests.alone import Alone

PLANTED = "planted-key-5519"


def others():
    """Every other address of this machine that a neighbor could knock on"""
    found = {"127.0.0.2"}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as line:
        try:
            line.connect(("192.0.2.1", 9))  # sends nothing; it only asks which address would be used
            found.add(line.getsockname()[0])
        except OSError:
            pass
    return found - {"127.0.0.1", "0.0.0.0"}


class Door(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = Alone().start()
        (cls.book.home / "keys.json").write_text(f'{{"groq": "{PLANTED}"}}', encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.book.close()

    def tearDown(self):
        """Whatever was thrown at it, it still answers, and quickly."""
        began = time.monotonic()
        self.assertEqual(self.book.ask("/data/books.json")[0], 200)
        self.assertLess(time.monotonic() - began, 1)

    def raw(self, sent, wait=3):
        """What comes back for bytes sent as they are"""
        with socket.create_connection(("127.0.0.1", self.book.port), wait) as line:
            try:
                line.sendall(sent)
                line.shutdown(socket.SHUT_WR)
                return b"".join(iter(lambda: line.recv(65536), b""))
            except OSError:
                return b""

    def test_Q18_no_other_device(self):
        for address in others():
            with self.assertRaises(OSError, msg=address):
                socket.create_connection((address, self.book.port), 2).close()

    def test_Q18_a_page_elsewhere_cannot_borrow_the_browser(self):
        for heads in ({"Host": "evil.example"}, {"Host": f"evil.example:{self.book.port}"}, {"Host": "127.0.0.1.evil.example"}, {"Sec_Fetch_Site": "cross-site"}, {"Sec_Fetch_Site": "same-site"}):
            self.assertEqual(self.book.ask("/mine/notes", **heads)[0], 403, heads)
            self.assertEqual(self.book.ask("/mine/note", {"verse": "Gen.1.1", "text": "x"}, **heads)[0], 403, heads)
        for address in ("/", "/mine/notes", "/data/books.json"):
            heads = self.book.ask(address, Origin="http://evil.example")[1]
            self.assertNotIn("Access-Control-Allow-Origin", heads)
            self.assertIn("frame-ancestors 'none'", heads["Content-Security-Policy"])

    def test_Q18_odd_paths(self):
        up = ("../", "..%2f", "%2e%2e/", "%2e%2e%2f", "..%5c", "..\\", "....//", "%252e%252e%252f", "..%c0%af", "//", "/./", "%00")
        ends = ("keys.json", "mine.db", "book.db", "server.log", "etc/passwd", "README.md", "src/serve/server.py", ".git/config", "bin/hebrew")
        luck = random.Random(18)
        paths = [f"{front}{step * deep}{end}" for front in ("/", "/js/", "/data/", "/fonts/", "/mine/", "/data/word/") for step in up for end in ends for deep in (1, 6)]
        for path in luck.sample(paths, 500) + [str(self.book.home / "keys.json"), "file:///etc/passwd", "http://evil.example/", "/mine/note", "/?" + "&".join(["a=b"] * 500)]:
            came = self.raw(f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n".encode())
            head = came.split(b"\r\n")[0]
            self.assertRegex(head, rb" (200|303|400|403|404|414) ", path)
            self.assertNotIn(PLANTED.encode(), came, path)
            self.assertNotIn(b"root:", came, path)
            if b" 200 " in head:
                self.assertIn(b"Confused Tongues", came, path)  # nothing but a page of the book itself

    def test_Q18_huge_requests(self):
        self.assertEqual(self.book.ask("/?find=" + "a" * 60_000)[0], 414)
        self.assertEqual(self.book.ask("/data/books.json", **{f"X_{n}": "a" * 200 for n in range(150)})[0], 431)
        for kind, most in server.HEAVIEST.items():
            came = self.raw(f"POST /mine/note HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: {kind}\r\nContent-Length: {most + 1}\r\n\r\n".encode() + b"x" * 100)
            self.assertIn(b" 403 ", came.split(b"\r\n")[0], kind)  # refused by its size alone, before it is read
        for size in ("-1", "1e9", "99999999999999999999", "0x10", ""):
            came = self.raw(f"POST /mine/note HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\nContent-Length: {size}\r\n\r\n".encode())
            self.assertIn(b" 403 ", came.split(b"\r\n")[0], size)
        deep = b'{"verse":' + b"[" * 9000 + b"]" * 9000 + b"}"
        self.assertIn(self.book.ask("/mine/note", deep)[0], (400, 403, 404))

    def test_Q18_words_it_does_not_know(self):
        for word in ("PUT", "DELETE", "OPTIONS", "TRACE", "CONNECT", "PATCH", "get"):
            self.assertIn(b" 501 ", self.raw(f"{word} /mine/note HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n".encode()).split(b"\r\n")[0], word)
        luck = random.Random(5)
        for _ in range(60):
            self.raw(luck.randbytes(luck.randint(1, 4000)), 1)
        self.assertNotIn("Traceback", self.book.log.read_text(encoding="utf-8"))

    def test_Q18_two_hundred_who_never_speak(self):
        """People who knock and say nothing do not keep the door shut for you."""
        waiting = [socket.create_connection(("127.0.0.1", self.book.port), 5) for _ in range(200)]
        try:
            began = time.monotonic()
            self.assertEqual(self.book.ask("/data/word/H6763.json")[0], 200)
            self.assertLess(time.monotonic() - began, 2)
        finally:
            for line in waiting:
                line.close()


if __name__ == "__main__":
    unittest.main()
