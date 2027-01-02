"""The eight steps of an answer: hear, find, search, gather, draft, check, show, keep. Each is told as it happens, and it always ends: with four checked sentences or with the plain facts."""

import time

from src.agent import fence, memory
from src.agent.model import form, port, preview
from src.agent.model.hosted import Problem
from src.agent.roles import librarian, measurer, reader, witness
from src.agent.task import Task
from src.claim import drawer
from src.data.books import title

TRIES, LONGEST = 2, 20  # drafts, and seconds for the whole of it
PLAIN = "The facts are laid out as they are."


def answer(kernel, text, way="typed", tell=lambda step: None):
    """Answer one question. tell is given each step as it happens; the last step holds the whole answer, and is returned too."""
    text = " ".join(text.split())[:300]
    if not text:
        raise ValueError("Type what you heard, such as: Eve ate an apple.")
    number, out = memory.keep(kernel.mine, text, way), {}

    def do():
        out.update(_steps(kernel, text, number, tell))
        return out["came"]
    said = kernel.one(Task("answer", str(number), "answer", f"Answer question {number}.", ("table:asked", "table:entry", "table:setting"), lambda: bool(out), do))
    if not out:
        raise ValueError(said)
    tell({"step": "show", **out})
    return out


def _steps(kernel, text, number, tell):
    began = time.monotonic()
    tell({"step": "hear", "line": f"You asked: {text}"})
    read = reader.read(kernel.db, text)
    kernel.step()
    care = fence.care(text, [c["claim"] for c in read["claims"][:1]] if read["kind"] == "claim" else (), read["verses"] if read["kind"] == "verse" else (), read["kind"] != "nothing")
    if care["near"]:
        return {"kind": "care", "number": number, "line": care["near"]["line"], "care": care, "read": read, "came": "Showed where to find a person to talk to."}
    if line := fence.outside(text, read, care["hard"]):
        return {"kind": "outside", "number": number, "line": line, "care": care, "read": read, "came": "It is outside the book." if line == fence.OUTSIDE else "Nothing was found."}
    if read["kind"] == "lesson":
        return {"kind": "lesson", "number": number, "care": care, "read": read, "came": "Opened the trainer."}
    if read["kind"] == "unsure":
        tell({"step": "find", "line": "More than one thing in the book could be meant."})
        return {"kind": "unsure", "number": number, "line": read["question"], "care": care, "read": read | {"titles": [title(v) for v in read["verses"][:3]]}, "came": "Asked which one was meant."}
    tell({"step": "find", "line": _found(read)})
    packet = librarian.gather(kernel.db, kernel.mine, read)
    kernel.step()
    tell({"step": "gather", "line": f"Opened {_many(len(packet['verses']), 'verse')} and {_many(len(packet['words']), 'word')}."})
    packet = measurer.measure(kernel.db, kernel.mine, packet, read["verses"] if read["named"] and len(read["verses"]) == 2 else ())
    kernel.step()
    if packet["links"]:
        tell({"step": "measure", "line": f"Found {_many(len(packet['links']), 'link')} to other verses, with the odds of each."})
    written = {"sentences": [], "by": "", "why": "", "preview": None}
    if packet["state"] == "not checked" and not care["hard"]:  # a checked answer needs no model, and a question that hurts gets none
        written = _draft(kernel, packet, began + LONGEST, tell)
    address = _address(read, packet)
    memory.found(kernel.mine, number, address)
    if written["sentences"]:
        written["entry"] = drawer.put(kernel.mine, packet | {"claim": packet["asked"]}, says=" ".join(s["text"] for s in written["sentences"]))
        tell({"step": "keep", "line": "Kept in the drawer, marked proposed, until you say yes."})
    came = f"Showed {_many(len(packet['verses']), 'verse')}, " + (f"with {_many(len(written['sentences']), 'sentence')} from {written['by']}." if written["sentences"] else "without a model.")
    return {"kind": "answer", "number": number, "read": read, "packet": packet, "written": written, "care": care, "address": address, "came": came}


def _draft(kernel, packet, until, tell):
    """Up to two drafts from the model, each sentence held against the facts. Empty when there is no model, no yes, no time or no sentence that stands."""
    maker, model = port.chosen(kernel.mine), port.model(kernel.mine, kernel.folder, kernel.wait)
    out = {"sentences": [], "by": "", "why": model.ready(), "preview": None, "dropped": []}
    if out["why"]:
        return out
    if not preview.agreed(kernel.mine, maker):
        return out | {"preview": preview.show(maker, packet), "why": "Nothing is sent before you have seen it."}
    asked = form.text(packet)
    for turn in range(TRIES):
        if time.monotonic() + model.longest() > until + 2 * (turn == 0):
            break
        tell({"step": "draft", "line": f"{model.title} is putting the facts into a few sentences."})
        kernel.step()
        try:
            said = model.ask(asked)
        except Problem as err:
            return out | {"why": f"{err} {PLAIN}"}
        good, bad = witness.check(packet, form.read(said, packet))
        tell({"step": "check", "line": f"{_many(len(good), 'sentence')} held up against the facts, {len(bad)} did not."})
        out["dropped"] += bad
        if good:
            return out | {"sentences": good, "by": model.title, "why": ""}
    return out | {"why": f"No sentence of the model held up. {PLAIN}"}


def _many(n, what):
    return f"{n} {what}{'s' * (n != 1)}"


def _found(read):
    if read["kind"] == "claim":
        return f"This is in the answer desk: {read['claims'][0]['claim']}."
    if read["kind"] == "verse":
        return f"{'The place' if read['named'] else 'The nearest wording'} is {title(read['verses'][0])}."
    return f"The word is {read['words'][0]['word']} {read['words'][0]['sound']}."


def _address(read, packet):
    """Where the same thing stands in the book."""
    if read["kind"] == "claim":
        return f"?claim={packet['number']}"
    if read["kind"] == "word":
        return f"?word={read['words'][0]['language']}{read['words'][0]['number']}"
    return f"?read={packet['verses'][0]['verse']}"
