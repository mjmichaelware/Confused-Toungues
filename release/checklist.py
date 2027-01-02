"""The lines of checklist.md, and which of them no person has signed yet."""

import re
from pathlib import Path

AT = Path(__file__).with_name("checklist.md")


def lines(at=AT):
    rows = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in Path(at).read_text(encoding="utf-8").splitlines() if line.startswith("|")]
    return [dict(zip(("what", "how", "who", "day"), row, strict=True)) for row in rows[2:]]


def unsigned(at=AT):
    """A line counts when it holds initials or a name somebody chose, and a day. A file without lines counts for nothing."""
    found = lines(at)
    return [one["what"] for one in found if not one["who"] or not re.match(r"20\d\d-\d\d-\d\d$", one["day"])] if found else ["the checklist is empty"]
