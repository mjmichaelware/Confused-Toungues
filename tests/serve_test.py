"""The phone's own server: what it answers, and whom it refuses."""

import http.client
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path

from src.serve import server


class Served(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.room = tempfile.TemporaryDirectory()
        os.environ["HEBREW_BOOK_MINE"] = str(Path(cls.room.name) / "mine.db")  # never the person's own file
        cls.server = server.make(0)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.room.cleanup()

    def ask(self, address, **headers):
        line = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        line.putrequest("GET", address, skip_host="Host" in headers)
        for name, value in headers.items():
            line.putheader(name.replace("_", "-"), value)
        line.endheaders()
        came = line.getresponse()
        body = came.read()
        line.close()
        return came, body

    def test_P03_only_this_device(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        for host in ("evil.example", "192.168.1.20:8766", ""):
            self.assertEqual(self.ask("/data/books.json", Host=host)[0].status, 403, host)
        self.assertEqual(self.ask("/data/books.json", Sec_Fetch_Site="cross-site")[0].status, 403)
        self.assertEqual(self.ask("/data/books.json")[0].status, 200)

    def send(self, address, body, kind="application/json", **headers):
        line = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        line.request("POST", address, body if isinstance(body, (bytes, str)) else json.dumps(body), {"Content-Type": kind, **headers})
        came = line.getresponse()
        text = came.read()
        line.close()
        return came.status, json.loads(text) if text[:1] in b"{[" else text

    def test_P03_only_the_books_own_page_can_change_anything(self):
        good = {"verse": "Gen.1.1", "text": "mine"}
        self.assertEqual(self.send("/mine/note", good)[0], 200)
        own = f"http://127.0.0.1:{self.port}"
        self.assertEqual(self.send("/mine/note", good, Origin=own)[0], 200)
        for status, asked in ((403, {"Origin": "http://evil.example"}), (403, {"Origin": "null"}), (403, {"Host": "evil.example"}), (403, {"Sec-Fetch-Site": "cross-site"}), (403, {"kind": "text/plain"}), (403, {"kind": "application/x-www-form-urlencoded"})):
            self.assertEqual(self.send("/mine/note", good, **asked)[0], status, asked)
        self.assertEqual(self.send("/mine/note", "x" * (server.HEAVIEST["application/json"] + 1))[0], 403)
        for body in ("", "[1]", "not json", '"text"'):
            self.assertEqual(self.send("/mine/note", body)[0], 400, body)
        for address in ("/data/books.json", "/", "/mine/", "/mine/nothing"):
            self.assertEqual(self.send(address, good)[0], 404, address)
        self.assertEqual(len(json.loads(self.ask("/mine/notes")[1])["notes"]), 2)
        self.assertEqual(self.ask("/mine/note")[0].status, 404)  # an address that changes something does not answer to GET

    def test_every_change_survives_nonsense(self):
        from src.serve.person import CHANGE
        for name in CHANGE:
            for body in ({}, {"number": "x", "verse": "Nowhere.1.1", "key": "x", "name": "x", "day": "x", "chapter": 7}, {"number": -1, "verse": None, "text": None}):
                status, said = self.send("/mine/" + name, body)
                self.assertIn(status, (200, 400, 404), (name, body, said))

    def test_records(self):
        books = json.loads(self.ask("/data/books.json")[1])
        self.assertEqual((len(books), sum(map(sum, (b[3] for b in books)))), (66, 23213 + 7939))
        self.assertEqual(json.loads(self.ask("/data/word/H6763.json")[1])["count"], 41)
        chapter = json.loads(self.ask("/data/chapter/Joel.3.json")[1])
        self.assertEqual((chapter["before"], chapter["verses"][0]["english"]), ("Joel.2", "Joel.2.28"))
        self.assertTrue(any("margin" in v for v in json.loads(self.ask("/data/chapter/1Kgs.7.json")[1])["verses"]))
        self.assertEqual(json.loads(self.ask("/find?q=Gen%202:22")[1])["place"]["verses"], ["Gen.2.22"])

    def test_wrong_addresses(self):
        for address in ("/data/word/H99999.json", "/data/word/x.json", "/data/chapter/Gen.51.json", "/data/", "/../src/data/fetch.py", "/%2e%2e/README.md", "/js/", "/?verse=Nope.1.1"):
            self.assertEqual(self.ask(address)[0].status, 404, address)
        self.assertEqual(self.ask("/?find=" + "a" * 3000)[0].status, 414)

    def test_guards(self):
        came, _ = self.ask("/")
        self.assertIn("default-src 'self'", came.headers["Content-Security-Policy"])
        self.assertEqual(came.headers["X-Content-Type-Options"], "nosniff")

    def test_no_record_over_200_kb(self):
        """The heaviest words and chapters, in the files as the public site will keep them."""
        for name in ("word/H853", "word/H3068", "word/H5921", "word/G2532", "word/G3588", "chapter/Ps.119", "chapter/Num.7", "chapter/1Kgs.8", "chapter/Luke.1", "chapter/Matt.26"):
            self.assertLess(len(self.ask(f"/data/{name}.json")[1]), 200_000, name)
