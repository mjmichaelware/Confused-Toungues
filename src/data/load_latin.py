"""The Clementine Vulgate, kept in its own numbers, with a map for the psalms, which it counts differently."""

from src.data import usfx


def english_psalm(chapter):
    """The King James psalm that a Clementine psalm opens."""
    if chapter <= 9 or chapter >= 148:
        return chapter
    return {113: 114, 114: 116, 115: 116, 146: 147, 147: 147}.get(chapter, chapter + 1)


def verses():
    """verse id in Latin numbers -> text"""
    return usfx.verses("lat-clementine.usfx.xml")
