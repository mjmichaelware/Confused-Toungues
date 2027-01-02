"""Where Hebrew and English verse numbers part. A verse that is not listed keeps its own number."""

import collections
import functools
import xml.etree.ElementTree as ET

from src.data.fetch import checked

NS = "{http://www.APTBibleTools.com/namespace}"


@functools.cache
def _map():
    whole, partly = {}, {}
    for node in ET.parse(checked("wlc/VerseMap.xml")).iter(NS + "verse"):
        hebrew, english = node.get("wlc").split("!")[0], node.get("kjv").split("!")[0]
        (whole if node.get("type") == "full" else partly).setdefault(hebrew, english)
    return whole, partly


def english_of(ref):
    """Hebrew verse -> the King James verse that holds it, or the larger part of it."""
    whole, partly = _map()
    return whole.get(ref) or partly.get(ref) or ref


def hebrew_of(refs):
    """King James verse -> every Hebrew verse that opens there, for the given Hebrew verses."""
    out = collections.defaultdict(list)
    for ref in refs:
        out[english_of(ref)].append(ref)
    return dict(out)
