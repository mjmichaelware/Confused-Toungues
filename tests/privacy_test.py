"""Atom Q-11: nothing about the person leaves. A secret word is planted wherever they could have put one, every door is used, and every line that goes out is read."""

import json
import unittest
from pathlib import Path
from unittest import mock

from src.agent.model import port
from src.data import store
from src.serve import export
from tests.alone import Alone
from tests.model_test import GOOD, Maker

SECRET, KEY = "xylophone", "key-7788-secret"
SPY = Path(__file__).parent / "spy"


class Leaves(unittest.TestCase):
    def setUp(self):
        self.maker = Maker()
        self.addCleanup(self.maker.server_close)
        self.addCleanup(self.maker.shutdown)
        self.maker.says = GOOD
        self.book = Alone()
        self.addCleanup(self.book.close)
        self.seen = self.book.home.parent / "seen"
        self.seen.touch()
        self.book.around |= {"PYTHONPATH": str(SPY), "SPY_LOG": str(self.seen), "SPY_MAKER": str(self.maker.server_address[1])}
        self.book.start()

    def out(self):
        return [json.loads(line) for line in self.seen.read_text(encoding="utf-8").splitlines()]

    def plant(self):
        """In a note, a question, a photo's name, a switch, a setting, and the log that holds them all."""
        self.book.read("/mine/note", {"verse": "Gen.3.16", "text": SECRET})
        self.book.read("/mine/page", {"name": "place", "value": "Gen.3.16"})
        self.book.ask("/mine/answer", {"text": f"{SECRET} {SECRET}"})
        self.book.ask("/mine/answer", {"text": f"my {SECRET} is broken and i am sad"})
        self.book.ask("/mine/opened", {"number": 1, "address": "?find=" + SECRET})
        self.book.ask("/mine/choice", {"name": "model name local", "value": SECRET})
        own = store.mine(self.book.home / "mine.db")
        store.choose(own, SECRET, SECRET)
        own.close()

    def test_Q11_nothing_goes_out_by_itself(self):
        self.plant()
        for address in ("/", f"/?find={SECRET}", f"/?ask={SECRET}", "/?verse=Gen.3.16", "/?settings=all", "/?log=all", "/?learn=today", "/how.html", f"/share?text={SECRET}", f"/find?q={SECRET}", f"/data/word/{SECRET}.json"):
            self.book.ask(address)
        for name in ("kept", "today", "notes", "done", "questions", "choices", "switches", "reading", "question"):
            self.book.ask("/mine/" + name)
        said = [self.book.run("bin/hebrew", word) for word in ("status", "doctor", "daily")]
        self.assertEqual(self.out(), [])
        self.assertEqual(self.maker.seen, [])
        for text in (*said, self.book.log.read_text(encoding="utf-8")):
            self.assertNotIn(SECRET, text)

    def test_Q11_what_goes_to_a_maker_is_the_question_and_its_facts(self):
        self.plant()
        self.book.read("/mine/choice", {"name": "key", "maker": "gemini", "value": KEY})
        self.book.read("/mine/choice", {"name": "model name", "maker": "gemini", "value": "small"})
        self.book.read("/mine/choice", {"name": "model", "value": "gemini"})
        steps = self.book.ask("/mine/answer", {"text": "gen 3:16"})[2].decode().splitlines()
        shown = json.loads(steps[-1])["written"]["preview"]
        self.assertEqual((self.out(), self.maker.seen), ([], []))  # shown first, sent never, until there is a yes
        self.book.read("/mine/choice", {"name": "yes send", "maker": "gemini", "value": True})
        said = json.loads(self.book.ask("/mine/answer", {"text": "gen 3:16"})[2].decode().splitlines()[-1])
        self.assertEqual(len(said["written"]["sentences"]), 1, said["written"])
        host = port.MAKERS["gemini"].address.split("/")[2]
        self.assertEqual([tuple(row) for row in self.out() if row[0] != "connect"], [("https", host)])
        (heads, body), = self.maker.seen
        self.assertEqual([m["content"] for m in body["messages"]], [shown["text"]])
        self.assertNotIn(SECRET, json.dumps([heads, body]))
        self.assertEqual(sorted(heads), ["Accept", "Accept-Encoding", "Authorization", "Connection", "Content-Length", "Content-Type", "Host", "User-Agent"])
        self.assertRegex(heads["User-Agent"], r"^Python-urllib/[\d.]+$")  # not who you are, nor which book
        for at in self.book.home.iterdir():
            if at.is_file() and at.suffix in (".log", ".html"):
                self.assertNotIn(KEY, at.read_text(encoding="utf-8"), at.name)

    def test_Q11_a_page_that_breaks_does_not_tell_what_you_typed(self):
        """The file that says what went wrong is the one a person would send to somebody who helps."""
        self.book.kill()
        self.book.start("-c", "from src.serve import routes, server\ndef bad(*given):\n    raise ValueError(str(given))\nroutes.find = bad\nserver.main()")
        self.assertEqual(self.book.ask(f"/find?q={SECRET}")[0], 500)
        written = self.book.log.read_text(encoding="utf-8")
        self.assertRegex(written, r"ValueError at .*src/serve/routes\.py:\d+ answer")
        self.assertNotIn(SECRET, written)

    def test_Q11_the_public_site_is_made_without_opening_your_part(self):
        with mock.patch.object(store, "mine", side_effect=AssertionError("The site asked for the person's own part.")):
            db = store.connect(readonly=True)
            self.addCleanup(db.close)
            out = self.book.home / "site"
            export.start(out, db)
            self.assertGreater(export.write(out, {"word/H6763": ["word/H6763"], "chapter/Gen.3": ["chapter/Gen.3"], "claims": ["claims"]})[0], 2)
        for at in out.rglob("*"):
            if at.is_file():
                self.assertNotIn(SECRET.encode(), at.read_bytes(), at.name)


if __name__ == "__main__":
    unittest.main()
