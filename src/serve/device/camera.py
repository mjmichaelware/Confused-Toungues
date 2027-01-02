"""A photo of a page, held just long enough to read it. The page in the browser takes it, turns it upright and shrinks it to 1600 dots; here it is checked, and gone after."""

import contextlib
import tempfile
from pathlib import Path

LARGEST = 3_000_000  # bytes; 1600 dots of print need far less
STARTS = {b"\xff\xd8\xff": ".jpg", b"\x89PNG\r\n\x1a\n": ".png"}


@contextlib.contextmanager
def held(photo):
    """A file with the photo in it, for as long as it is being read. It is deleted whatever happens."""
    end = next((end for start, end in STARTS.items() if photo.startswith(start)), None)
    if not end:
        raise ValueError("That is not a photo.")
    if len(photo) > LARGEST:
        raise ValueError("That photo is too large.")
    with tempfile.TemporaryDirectory(prefix="page-") as folder:
        at = Path(folder) / ("page" + end)
        at.write_bytes(photo)
        yield at
