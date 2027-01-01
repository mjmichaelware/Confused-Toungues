"""King James text. Words the translators added are marked, and are not proof."""

from src.data.fetch import gate

OSIS = "{http://www.bibletechnologies.net/2003/OSIS/namespace}"


def read(path, digest):
    import xml.etree.ElementTree as ET

    raw = gate(path, digest)
    root = ET.fromstring(raw)
    out = {}
    now = None

    def walk(node, skip, added):
        nonlocal now
        if node.tag == OSIS + "verse":
            if node.get("sID"):
                now = node.get("osisID")
                out.setdefault(now, [])
            elif node.get("eID"):
                now = None
        skipping = skip or node.tag in (OSIS + "note", OSIS + "title")
        this_added = added or (node.tag == OSIS + "transChange" and node.get("type") == "added")
        if now and not skipping and node.text:
            out[now].append({"text": node.text, "added": this_added})
        for child in list(node):
            walk(child, skipping, this_added)
            if now and not skipping and child.tail:
                out[now].append({"text": child.tail, "added": added})

    walk(root, False, False)
    return out


def plain(pieces):
    return " ".join("".join(piece["text"] for piece in pieces).split())


def added(pieces):
    return " ".join("".join(piece["text"] for piece in pieces if piece["added"]).split())
