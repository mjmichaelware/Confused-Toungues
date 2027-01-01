"""Where Hebrew and English verse numbers part. Unlisted verses keep their own number."""

import xml.etree.ElementTree as ET

from src.data.fetch import gate

NS = "{http://www.APTBibleTools.com/namespace}"


def differences(path, digest):
    raw = gate(path, digest)
    found = {}
    for node in ET.fromstring(raw).iter(NS + "verse"):
        found[node.get("wlc")] = {"english": node.get("kjv"), "type": node.get("type")}
    return found


def english_of(hebrew_id, mapping):
    row = mapping.get(hebrew_id)
    if row is None:
        return hebrew_id
    # A partial such as 1Kgs.22.43!b is the second half of that English verse.
    return row["english"].split("!")[0]
