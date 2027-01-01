"""Read the claim files. A claim starts with '= '. The book holds 355."""

from pathlib import Path


def claims(root):
    records = []
    for path in sorted(Path(root).glob("*.txt")):
        current = None
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("= "):
                if current:
                    records.append(current)
                current = {"title": line[2:].strip(), "file": path.name, "lines": []}
            elif current is not None and line.strip():
                current["lines"].append(line)
        if current:
            records.append(current)
    return records
