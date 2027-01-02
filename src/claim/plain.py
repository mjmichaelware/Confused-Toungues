"""An answer with no model and no network: the packet laid out under fixed headings. Anything not known is said to be not known."""

from src.data.books import title

NOT_CHECKED = "Nobody has checked this one for the book yet. Below are the words themselves, so you can look."
NOBODY_LOOKED = "Not checked. This does not mean that nobody argues about it."


def _word(w):
    name = f"{w['word']} {w['sound']}".strip()
    line = f"{name}: {w['gloss']}. {w['count']:,} {'use' if w['count'] == 1 else 'uses'}"
    if w["books"]:
        line += f", all in {w['books'][0][0]}" if len(w["books"]) == 1 else ", most in " + ", ".join(f"{b} {n}" for b, n in w["books"][:3])
    if w["partners"]:
        line += ". " + ("Old Greek: " if w["language"] == "H" else "Stands for the Hebrew: ") + ", ".join(f"{f} {s} {p}%" for f, s, p in w["partners"])
    return line


def lines(packet):
    """[(heading, text)] in reading order."""
    out = [("CLAIM", packet["claim"])]
    if packet["state"] == "not checked":
        out.append(("STATE", NOT_CHECKED))
    elif packet["state"] == "proposed":
        out.append(("STATE", "Proposed. It waits for your yes and is not part of the book."))
    if not packet["verses"]:
        out.append(("PASSAGE", "No verse was found for this. Try a place, such as Genesis 2:21, or a few words of the verse."))
    for v in packet["verses"]:
        out.append(("PASSAGE", f"{v['title']}. {''.join(w[0] + w[1] for w in v['words']).replace('׀ ', '').strip()}"))
        if "kjv" in v["versions"]:
            where = "" if v["english"] == v["verse"] else f" ({title(v['english'])} in English)"
            out.append(("KING JAMES" + where, v["versions"]["kjv"]))
    out += [("WORD", _word(w)) for w in packet["words"]] + [("COMPARE", _word(w)) for w in packet["compare"]]
    out += [("ABSENT", f"{w['word']} {w['sound']} ({w['gloss']}) is nowhere in {w['inside']}") for w in packet["absent"]]
    if packet["state"] == "not checked":
        out += [("STILL ARGUED", r["reading"]) for r in packet["readings"]] or [("STILL ARGUED", NOBODY_LOOKED)]
    else:
        out += [(head, packet[key]) for head, key in (("SAYS", "says"), ("DOES NOT SAY", "does_not"), ("STILL ARGUED", "argued"), ("SAY IT", "aloud")) if packet.get(key)]
    out += [("COPIES", f"{title(r['verse'])}: {r['note']}" + (" Not yet checked." if r["mark"] != "seen" else "")) for r in packet["copies"]]
    out += [("ALSO ASKED", claim) for _, claim in packet["others"]]
    return out


def text(packet):
    return "\n".join(f"{head}: {line}" for head, line in lines(packet))
