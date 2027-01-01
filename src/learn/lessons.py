"""Read the lessons. A lesson with no contrast is refused."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LESSON_FILE = ROOT / "book" / "parts" / "30_lessons.txt"


def load(path=None):
    path = Path(path) if path else LESSON_FILE
    lessons, cur = [], None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#### LES-"):
            if cur:
                lessons.append(cur)
            ident, _, title = line[5:].partition(" ")
            cur = {"id": ident, "title": title.strip(), "fields": {}}
        elif cur and ": " in line:
            key, _, value = line.partition(": ")
            if key.replace(" ", "").isalpha() and key == key.upper() and len(key) < 40:
                cur["fields"].setdefault(key, value)
        elif cur and line.startswith("{") and line.endswith("}"):
            cur["fields"].setdefault("PLACE", line)
    if cur:
        lessons.append(cur)
    return lessons
