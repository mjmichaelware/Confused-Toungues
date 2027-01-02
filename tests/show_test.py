"""Atom Q-07: the twenty words that a screen gets wrong first. What they look like is proved in a browser by tests/browser_proof.js; here, that they are the words of the text, and that the faces which draw them are the ones in this folder."""

import hashlib
import re
import unittest
from pathlib import Path

from src.data.store import connect

ROOT = Path(__file__).resolve().parents[1]
# A face is part of the book. Change one only on purpose: put its new mark here, draw the picture again with DRAW_AGAIN=1 node tests/browser.js Q-07, and look at tests/hand/show.png.
FACES = {"greek-marks.woff2": "2fa52038cebb0172", "greek.woff2": "17d3e8cd04c80180", "hebrew-bold.woff2": "31393003af6d3cb4", "hebrew.woff2": "01f31bbc623e3e55", "heebo.woff2": "e7c7a5a9365503ec", "latin-italic.woff2": "2b09d8e28bbbe1ef", "latin.woff2": "87a8a20c2e571ec1", "noto.woff2": "4ee7741d7eb55f91"}


class Shown(unittest.TestCase):
    def test_Q07_the_words_are_the_text(self):
        rows = [line.split("\t") for line in (ROOT / "tests" / "hand" / "show.txt").read_text(encoding="utf-8").splitlines() if line[0] != "#"]
        self.assertEqual(len(rows), 20)
        db = connect(readonly=True)
        self.addCleanup(db.close)
        for verse, position, word, _ in rows:
            self.assertEqual(db.execute("SELECT text FROM word WHERE verse = ? AND position = ?", (verse, position)).fetchone()[0], word, verse)
        marks = {c for _, _, word, _ in rows for c in word if c < "\u05d0"}
        vowels = {chr(n) for n in range(0x5B0, 0x5BE)} | {"\u05bf", "\u05c1", "\u05c2"}
        self.assertEqual(vowels - marks, set())  # every vowel and point there is

    def test_Q07_the_faces_stand_beside_the_code(self):
        here = {at.name: hashlib.sha256(at.read_bytes()).hexdigest()[:16] for at in sorted((ROOT / "web" / "fonts").glob("*.woff2"))}
        self.assertEqual(here, FACES)
        asked = set(re.findall(r'url\("\.\./fonts/([^"]+)"\)', (ROOT / "web" / "css" / "type.css").read_text(encoding="utf-8")))
        self.assertLessEqual(asked, set(here))


if __name__ == "__main__":
    unittest.main()
