"""Atom Q-08: with the network cut, everything opens. Here the book itself is cut off and every address is asked for; tests/browser_proof.js does the same to the browser."""

import json
import re
import unittest
from pathlib import Path

from src.serve.server import GUARD
from tests.alone import ROOT, Alone
from tests.speed_test import addresses

SPY = Path(__file__).parent / "spy"
# What a page can fetch by itself. A plain link that a person may touch is not among them.
FETCHED = re.compile(r"""(?:\bsrc=|\burl\(|@import|\bfrom |\bimport\(|\bfetch\(|new (?:Worker|EventSource|WebSocket)\(|sendBeacon\(|<link[^>]*\bhref=)\s*["'`]?((?:https?:|wss?:)?//[^\s"'`)]+)""")


class CutOff(unittest.TestCase):
    def test_Q08_the_book_answers_with_the_network_cut(self):
        book = Alone()
        self.addCleanup(book.close)
        seen = book.home.parent / "seen"
        seen.touch()
        book.around |= {"PYTHONPATH": str(SPY), "SPY_LOG": str(seen), "SPY_MAKER": "1"}
        book.start()
        for address in addresses():
            self.assertEqual(book.ask(address)[0], 200, address)
        self.assertEqual(json.loads(book.ask("/mine/answer", {"text": "eve ate an apple"})[2].splitlines()[-1])["kind"], "answer")
        for word in ("status", "daily"):
            self.assertNotIn("Traceback", book.run("bin/hebrew", word), word)
        self.assertEqual(seen.read_text(encoding="utf-8"), "")

    def test_Q08_no_file_of_the_site_fetches_from_elsewhere(self):
        files = [at for at in (ROOT / "web").rglob("*") if at.suffix in (".html", ".css", ".js", ".webmanifest", ".json", ".svg")]
        self.assertGreater(len(files), 60)
        self.assertEqual({at.name: found for at in files if (found := FETCHED.findall(at.read_text(encoding="utf-8")))}, {})
        for bad in ('<script src="https://a.example/x.js">', "url(//a.example/f.woff2)", '@import "https://a.example/a.css"', 'fetch("https://a.example")', '<link rel="stylesheet" href="https://a.example/f.css">'):
            self.assertTrue(FETCHED.search(bad), bad)
        rule = GUARD["Content-Security-Policy"]
        self.assertIn("default-src 'self'", rule)
        self.assertNotIn("http", rule)


if __name__ == "__main__":
    unittest.main()
