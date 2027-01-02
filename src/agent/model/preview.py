"""You see what leaves the phone before it leaves for the first time. The yes counts for that maker alone, and can be taken back."""

from src.agent import permit
from src.agent.model import form
from src.agent.model.port import MAKERS


def agreed(mine, maker):
    """True when nothing leaves the phone, or when the person has said yes to this maker."""
    if MAKERS[maker].file == "local":
        return True
    try:
        permit.check(mine, "send", maker)
    except permit.Refused:
        return False
    return True


def show(maker, packet):
    """The exact text, to whom it would go, and what that maker may do with it."""
    return {"maker": maker, "title": MAKERS[maker].title, "address": MAKERS[maker].address, "says": MAKERS[maker].says, "text": form.text(packet)}
