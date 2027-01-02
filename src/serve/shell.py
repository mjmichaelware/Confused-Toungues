"""The files that make a page, and the number of this release. The number is made from the files themselves, so nobody can forget to change it."""

import hashlib
import json
import re
from pathlib import Path

from release import version
from src.data import fetch, number

WEB = Path(__file__).resolve().parents[2] / "web"
LATER = {"fonts/heebo.woff2", "fonts/noto.woff2"}  # only one exercise needs these; they are kept when it is first opened


def files():
    """Every file a page may need, by its address."""
    return sorted(str(at.relative_to(WEB)) for at in WEB.rglob("*") if at.is_file() and at.name not in ("index.html", "sw.js") and str(at.relative_to(WEB)) not in LATER)


def release(names=None):
    """Twelve letters and numbers that change when any file changes."""
    whole = hashlib.sha256()
    for name in names or [*files(), "index.html", "sw.js"]:
        whole.update(name.encode() + (WEB / name).read_bytes())
    return whole.hexdigest()[:12]


def dress(text):
    """A page with both numbers at its foot, and one mark at its head by which the browser knows which kept records are out of date."""
    line = version.line()
    return text.replace('<html lang="en">', f'<html lang="en" data-book="{release()}-{re.sub("[^a-z0-9]+", "-", line.lower()).strip("-")}">', 1).replace("<!-- edition -->", line)


def worker():
    """The offline helper, with the release and the list of files written into it."""
    text = (WEB / "sw.js").read_text(encoding="utf-8")
    return text.replace('"RELEASE"', json.dumps(f"{release()}-{number.read(fetch.home() / 'links')}")).replace('["FILES"]', json.dumps(files())).encode()
