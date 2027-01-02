"""What the agent does without being asked. Each night: a copy of your part, and the next day made ready. Each week: the numbers, and the answers that wait for you."""

import datetime
import json
from pathlib import Path

from src.agent.task import Task
from src.claim import drawer
from src.data.store import choose, setting
from src.learn import pick, plan, turn
from src.link.chance import numbers as link_numbers
from src.read import today as verse_of_today
from src.serve import backup
from src.serve.device import notice

BOOK = Path(__file__).resolve().parents[2] / "book"
READY, EVENING = "made ready", 20  # from eight in the evening on, the day being made ready is the next one


def day_ahead(now):
    return (now + datetime.timedelta(hours=24 - EVENING)).date()


def copy(kernel, day):
    """One copy a night, opened and counted before the oldest goes."""
    at = kernel.folder / backup.FOLDER / f"{day}.db"

    def do():
        found = backup.nightly(kernel.mine, kernel.folder, day)
        many = len(backup.every(kernel.folder))
        return f"Copied {sum(found.values()):,} rows, opened the copy and counted them again. {many} {'copy is' if many == 1 else 'copies are'} kept."
    return Task("copy", day, "copy", "Copy your part of the book.", ("file:copies",), at.exists, do)


def ready(kernel, day):
    """The pairs, the verse and the lesson of a day, each opened once, so that none of it can fail in the morning."""
    date = datetime.date.fromisoformat(day)

    def do():
        pairs, verse = [row["key"] for row, _ in pick.sitting(kernel.db, kernel.mine, date)], verse_of_today.verse(kernel.db, kernel.mine)
        for key in pairs:
            kernel.step()
            turn.mark(kernel.db, kernel.mine, key)
        lesson = plan.week(kernel.db, kernel.mine, date)[0]["lesson"]
        choose(kernel.mine, READY, json.dumps({"day": day, "pairs": pairs, "verse": verse and verse["verse"], "lesson": lesson and lesson["number"]}))
        parts = [f"{len(pairs)} pairs"] * bool(pairs) + [f"lesson {lesson['number']}"] * bool(lesson) + [verse["title"]] * bool(verse)
        return f"{date:%A} is ready: {', '.join(parts)}."

    def done():
        return date < kernel.clock().date() or date.weekday() == plan.rest_day(kernel.mine) or held(kernel.mine).get("day") == day
    return Task("ready", day, "prepare", f"Make {date:%A} ready.", ("table:setting", "table:met"), done, do)


def held(mine):
    """What was made ready last."""
    return json.loads(setting(mine, READY, "{}"))


def quiet_line(kernel, day):
    """One line on the phone in the daytime, if the person wants one."""
    def do():
        now, said = kernel.clock(), held(kernel.mine)
        line = f"{len(said['pairs'])} pairs and a verse are ready." if said.get("day") == day and said.get("pairs") else "A verse is ready."
        return "Showed: " + line if notice.show(kernel.mine, now, line) else "The phone did not show it."
    return Task("quiet_line", day, "notice", "Show one line on the phone.", ("table:setting",), lambda: not notice.wanted(kernel.mine, kernel.clock()), do)


def _weekly(name, kind, line, look):
    """A maker of a job that is done once a week and only reports."""
    def make(kernel, week):
        def do():
            said = look(kernel)
            choose(kernel.mine, "did " + name, week)
            return said
        return Task(name, week, kind, line, ("table:setting",), lambda: setting(kernel.mine, "did " + name) == week, do)
    return make


def changed_numbers(db):
    """[line] for every count in the database that is not the count in the book."""
    book = json.loads((BOOK / "measured.json").read_text(encoding="utf-8"))
    one = lambda text, *given: db.execute(text, given).fetchone()[0]  # noqa: E731
    size = book["size"]
    look = [("Hebrew verses", size["verses"], one("SELECT count(*) FROM verse WHERE plane != 'greek'")),
            ("different Hebrew words", size["lemmas"], one("SELECT count(DISTINCT lemma) FROM use WHERE language = 'H'")),
            ("links between verses", sum(link_numbers().get("stored", {}).values()), one("SELECT count(*) FROM link"))]
    look += [(f"uses of {code}", row["count"], one("SELECT count(*) FROM use WHERE language = ? AND lemma = ?", code[0], int(code[1:]))) for code, row in book["probes"].items()]
    return [f"{name}: the book says {want:,}, the database holds {have:,}" for name, want, have in look if want != have]


def _numbers(kernel):
    wrong = changed_numbers(kernel.db)
    return "Changed: " + "; ".join(wrong) + "." if wrong else "Every number is still the one in the book."


def _drafts(kernel):
    wait = [e["claim"] for e in drawer.every(kernel.mine) if e["state"] == "proposed"]
    return f"{len(wait)} wait{'s' * (len(wait) == 1)} for your yes: {'; '.join(wait[:5])}." if wait else "None wait."


MAKERS = {"copy": copy, "ready": ready, "quiet_line": quiet_line, "numbers": _weekly("numbers", "check", "Check the numbers against the book.", _numbers),
          "drafts": _weekly("drafts", "check", "List the answers that wait for you.", _drafts)}


def due(kernel):
    """The jobs of this hour, in order. Each looks for itself whether it was done."""
    now = kernel.clock()
    ahead, today, (year, week, _) = day_ahead(now).isoformat(), now.date().isoformat(), now.isocalendar()
    return [MAKERS["copy"](kernel, today), MAKERS["ready"](kernel, ahead), MAKERS["quiet_line"](kernel, today),
            *(MAKERS[name](kernel, f"{year}-{week:02}") for name in ("numbers", "drafts"))]

