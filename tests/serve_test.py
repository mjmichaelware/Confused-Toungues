"""The phone's own server: what it answers, and whom it refuses."""

import http.client
import json
import threading
import unittest

from src.serve import server


class Served(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = server.make(0)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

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
