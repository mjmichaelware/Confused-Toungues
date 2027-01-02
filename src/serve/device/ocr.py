"""Print to words, and words to the verse they come from. The reader is tesseract, free, on the phone itself. Get its Hebrew once: python3 -m src.serve.device.ocr"""

import collections
import math
import shutil
import subprocess
import sys

from src.data import fetch
from src.data.books import title
from src.data.clean import letters
from src.serve.device import camera

COMMAND, LONGEST = "tesseract", 20
HEBREW = {"repository": "tesseract-ocr/tessdata_fast", "commit": "88169441a5a6de8aa40939d709b3db1ab4270774", "path": "heb.traineddata", "bytes": 961404,
          "sha256": "11f9e43ab227f786352a50f75c94c2e9906f1baba86d93276da19da7ce0904db", "licence": "Apache 2.0"}
ALIKE = str.maketrans("חתדךםזןג", "ההררסוונ")  # letters a camera mixes up; folded in the photo and in the text alike, so the vowel marks and these slips do no harm
LEAST, NEAR = 3, .5  # words a verse must share with the photo, and the share of a verse's words that must be there


def ready():
    """What is missing, as one line with the command that mends it, or an empty text."""
    if not shutil.which(COMMAND):
        return "The page reader is not installed. In Termux: pkg install tesseract"
    if not fetch.place(HEBREW).exists():
        return "The page reader has no Hebrew yet. In Termux: python3 -m src.serve.device.ocr"
    return ""


def words(photo):
    """The Hebrew words in a photo, letters only."""
    if line := ready():
        raise ValueError(line)
    with camera.held(photo) as at:
        command = [COMMAND, str(at), "stdout", "-l", "heb", "--tessdata-dir", str(fetch.place(HEBREW).parent), "--psm", "6"]
        try:
            said = subprocess.run(command, timeout=LONGEST, capture_output=True, text=True, check=False).stdout
        except subprocess.TimeoutExpired:
            return []
    return [w for w in (letters(x) for x in said.replace("־", " ").replace('"', " ").split()) if len(w) > 1]


def shape(text):
    return text.translate(ALIKE)


def verses(db, seen):
    """[{verse, title, found, of}]: the verses whose words stand in the photo, in the order of the book. Real words of the text decide; what the reader made up matches nothing."""
    wanted = {shape(w) for w in seen}
    joined = {shape(a + b) for a, b in zip(seen, seen[1:])}  # two words read as one in the text, or one cut in two by the photo
    held, sizes = collections.defaultdict(set), collections.Counter()
    spread = collections.Counter()
    for r in db.execute("SELECT w.verse, w.bare FROM word w JOIN verse v ON v.id = w.verse WHERE v.plane != 'greek' AND length(w.bare) > 1"):
        form = shape(r["bare"])
        sizes[r["verse"]] += 1
        if form in wanted or form in joined:
            held[r["verse"]].add(form)
            spread[form] += 1
    worth = {ref: sum(math.log2(300000 / spread[form]) for form in forms) for ref, forms in held.items() if len(forms) >= LEAST}
    if not worth:
        return []
    top = max(worth, key=worth.get)
    place = dict(db.execute("SELECT id, place FROM verse").fetchall())
    near = [ref for ref in worth if abs(place[ref] - place[top]) < 40 and len(held[ref]) >= NEAR * sizes[ref]] or [top]
    return [{"verse": ref, "title": title(ref), "found": len(held[ref]), "of": sizes[ref]} for ref in sorted(near, key=place.get)]


if __name__ == "__main__":
    fetch.fetch_one(HEBREW)
    print(ready() or "The page reader can read Hebrew.")
    sys.exit(bool(ready()))
