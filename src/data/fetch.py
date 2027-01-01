"""Download a pinned file, then refuse it if the bytes are not the ones named."""

import hashlib
from pathlib import Path


class ShortFile(Exception):
    pass


class HashMismatch(Exception):
    pass


def commit_download(part: Path, dest: Path, expected: int) -> None:
    """Rename only when the size is the size that was promised. A short file never lands."""
    got = part.stat().st_size if part.exists() else -1
    if got != expected:
        part.unlink(missing_ok=True)
        raise ShortFile(dest.name)
    part.replace(dest)


def gate(path: Path, expected: str) -> bytes:
    """Hash before any parser. A large-file pointer is text, not the file."""
    data = Path(path).read_bytes()
    if data.startswith(b"version https://git-lfs"):
        raise HashMismatch(f"{Path(path).name} is a pointer, not the file")
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected:
        raise HashMismatch(Path(path).name)
    return data
