"""Read a page, then delete the picture. Nothing is kept."""

from pathlib import Path


def take(path):
    path = Path(path)
    data = path.read_bytes()
    path.unlink()
    return data
