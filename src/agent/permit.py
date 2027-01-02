"""What the agent may do by itself, what needs the person's yes first, and what is never its own act. Anything not named here is never."""

from src.data.store import choose, setting

MAY = {"read": "look things up", "copy": "copy your part of the book on this phone and drop its own oldest copy", "prepare": "get tomorrow ready", "check": "check the numbers", "notice": "show one line on this phone, if you turned that on", "answer": "answer what you asked"}
ASK = {"send": "send your question and its facts to a model on the network", "listen": "send your voice to the maker of the recognizer"}
NEVER = ("spend", "post", "delete", "install", "settings", "contact")
SAYS = {"spend": "It never spends.", "post": "It never posts.", "delete": "It never deletes what is yours.", "install": "It never installs.",
        "settings": "It never changes your settings.", "contact": "It never writes to anyone."}


class Refused(Exception):
    """This is not the agent's to do."""


def check(mine, kind, to=""):
    """Nothing when the act may go on. Otherwise Refused, with a reason a person can read."""
    if kind in MAY:
        return
    if kind in ASK:
        if setting(mine, _name(kind, to)) == "yes":
            return
        raise Refused(f"It needs your yes before it may {ASK[kind]}.")
    raise Refused(SAYS.get(kind, f"Nobody has given it leave to {kind}."))


def _name(kind, to):
    return f"yes {kind} {to}".strip()


def agree(mine, kind, to="", yes=True):
    """The person's answer, kept for this one maker. Only a button calls this."""
    if kind not in ASK:
        raise ValueError("That can never be allowed.")
    choose(mine, _name(kind, to), "yes" if yes else "no")
