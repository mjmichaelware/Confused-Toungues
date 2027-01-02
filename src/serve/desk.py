"""Where the person and the agent meet: ask, stop, see what was done, choose, and take your part away or back. All of it stays on this phone."""

import tempfile
from pathlib import Path

from src.agent import flow, limits, lock, log, memory, permit
from src.agent.__main__ import STOPPED, WAITS
from src.agent.kernel import HELD, WORK, Gap, Kernel, Stopped, go, rests, stop
from src.agent.model import port
from src.agent.model.hosted import Problem
from src.agent.roles import asker
from src.claim import drawer
from src.data.fetch import home
from src.data.store import choose, setting
from src.serve import backup, settings
from src.serve.device import ocr, speech
from src.serve.nothere import NotHere

WHY = (log.Broken, Gap, Stopped, limits.Halt, lock.Taken, permit.Refused, Problem, ValueError)  # each of these has a line a person can read


def _plainly(does):
    """The same act, with every refusal told as a plain line."""
    def act(db, mine, sent, date):
        try:
            return does(db, mine, sent, date)
        except WHY as err:
            raise ValueError(str(err)) from err
    return act


def done(db, mine, asked, date):
    """What the agent did, by day, with what holds it back now."""
    row, folder = setting(mine, log.BROKEN), home()
    return {"days": log.days(mine, asked.get("before")), "broken": log.line(row) if row else "", "held": setting(mine, HELD), "waits": STOPPED if rests(folder, date) else setting(mine, WAITS),
            "runs": lock.holder(folder) is not None, "may": permit.MAY, "ask": permit.ASK, "never": list(permit.SAYS.values()), "limits": limits.get(mine)}


def questions(db, mine, asked, date):
    return {"asked": memory.every(mine), "drafts": [e | {"says": drawer.get(mine, e["entry"]).get("says", "")} for e in drawer.every(mine)], "photo": ocr.ready()}


def choices(db, mine, asked, date):
    return settings.page(mine, home()) | {"copies": [at.stem for at in backup.every(home())]}


def copy(db, mine, asked, date):
    """Your part of the book as one file, to be saved where you choose. Nothing is sent anywhere."""
    with tempfile.TemporaryDirectory(prefix="copy-") as folder:
        at = Path(folder) / "copy.db"
        backup.copy(mine, at)
        return at.read_bytes()


def question(db, mine, asked, date):
    return asker.ask(db, mine, date) or {"say": "Nothing is waiting today.", "turn": None}


def mark(db, mine, asked, date):
    return asker.show(db, mine, asked.get("key", ""))


READ = {"done": done, "questions": questions, "choices": choices, "copy": copy, "question": question, "its-mark": mark}


def _kernel(db, mine):
    return Kernel(db, mine, home(), asked=True)


def answer(db, mine, sent, date):
    """The eight steps, told one by one. The last line holds the answer, or the reason why there is none."""
    def run(tell):
        try:
            flow.answer(_kernel(db, mine), str(sent.get("text", "")), str(sent.get("way", "typed")), tell)
        except WHY as err:
            tell({"step": "problem", "line": str(err)})
    return run


def halt(db, mine, sent, date):
    """The stop button, and its way back. On the page of an answer it ends that answer only."""
    go(home()) if sent.get("on") is True else stop(home(), rest=sent.get("only") != "answer")
    return done(db, mine, {}, date)


def looked(db, mine, sent, date):
    """The person has read why the agent stands still, and lets it go on. A broken log is first kept whole in a file."""
    kept = log.start_over(mine, home()) if setting(mine, log.BROKEN) else ""
    choose(mine, HELD, "")
    return done(db, mine, {}, date) | {"kept": kept}


def opened(db, mine, sent, date):
    memory.opened(mine, int(sent.get("number", 0)), str(sent.get("address", ""))[:200])
    return {}


def erase(db, mine, sent, date):
    with lock.only_one(home(), WORK, 30):
        return {"gone": memory.erase(mine, backup.every(home()))}


def chose(db, mine, sent, date):
    with lock.only_one(home(), WORK, 30):
        settings.change(mine, home(), sent)
    return choices(db, mine, {}, date)


def names(db, mine, sent, date):
    """The models of one maker, asked for when the person presses the button. The key goes out with it, and nothing else."""
    maker = str(sent.get("maker", ""))
    if maker not in port.MAKERS:
        raise NotHere("There is no such maker.")
    return {"names": port.model(mine, home(), _kernel(db, mine).wait, maker).names()}


def draft(db, mine, sent, date):
    """Your yes or no to an answer that waits in the drawer."""
    number = int(sent.get("entry", 0))
    if not drawer.get(mine, number):
        raise NotHere("There is no such answer in the drawer.")
    (drawer.keep if sent.get("keep") is True else drawer.throw_away)(mine, number)
    return questions(db, mine, {}, date)


def listen(db, mine, sent, date):
    """What the phone's own recognizer heard."""
    if not speech.allowed(mine):
        raise ValueError(speech.SAYS)
    return {"heard": speech.listen(mine)}


def closed(db, mine, sent, date):
    """Your word on the open question of the trainer."""
    return {"back": asker.close(_kernel(db, mine), str(sent.get("key", "")), str(sent.get("words", "")), sent.get("clear") is True, date).isoformat()}


CHANGE = {name: _plainly(does) for name, does in {"answer": answer, "stop": halt, "looked": looked, "opened": opened, "erase": erase, "choice": chose, "names": names, "draft": draft, "listen": listen, "its-answer": closed}.items()}


def photo(db, mine, sent, date):
    """A photo of a Hebrew page, read on this phone and gone after."""
    seen = ocr.words(sent)
    found = ocr.verses(db, seen)
    many = f"{len(seen)} Hebrew word{'s' * (len(seen) != 1)}"
    return {"words": seen[:200], "verses": found, "line": f"Read {many}. This is {found[0]['title']}." if len(found) == 1 else f"Read {many}. These are {found[0]['title']} to {found[-1]['title']}." if found else
            f"Read {many}, but no verse of the Bible has enough of them. Try more light, and hold the phone flat above the page."}


def restore(db, mine, sent, date):
    """Take a copy back. What stood before is kept beside it, and a file that is anything else is refused."""
    with lock.only_one(home(), WORK, 30):
        found, before = backup.restore(mine, sent, home())
        line = f"It is back: {sum(found.values()):,} rows. What stood before is kept on this phone as {before}."
        if not setting(mine, log.BROKEN):
            log.add(mine, "agent", "Take a copy back.", effect=line, of=log.add(mine, "you", "Take a copy back."))
    return {"line": line}


GIVEN = {"photo": _plainly(photo), "restore": _plainly(restore)}
