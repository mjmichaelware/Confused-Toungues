"""Two numbers, since the program and its data change apart. They are shown together at the foot of every page."""

from src.data import fetch, number

CODE = "0.9.0"  # by hand: the first number for a change that breaks what people kept, the second for something new, the third for a mended fault
DATA = "00f94ca6bc7c"  # what python3 -m src.link says at its end. New sources or new answers change it, and it is written here only when someone has seen what moved


def line(folder=None):
    """What the foot of a page says: this program, and the data that is really here"""
    here = number.read(folder or fetch.home() / "links")
    return f"Program {CODE}, data {here or 'not numbered'}."
