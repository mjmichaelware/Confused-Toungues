"""The Measurer puts the odds beside every number that could mislead. It never says what a number means for anyone's faith."""

from src.agent.tools import call
from src.data.books import title
from src.link.bridge import NONE
from src.read.margin import luck


def measure(db, mine, packet, pair=()):
    """The packet with its twin numbers: for each link how often luck makes one as strong, and for two named verses the road between them or the plain no."""
    links = [link | {"odds": luck({"verse_a": link["a"], "verse_b": link["b"], "plane": link["plane"], "language": link["language"], "bits": link["bits"]}),
                     "titles": [title(link["a"]), title(link["b"])]} for link in packet["links"]]
    out = packet | {"links": links}
    if len(pair) == 2:
        found = call(mine, db, "bridge", a=pair[0], b=pair[1])
        lucky, tried = found["by_luck"]
        out["bridge"] = found | {"titles": [title(pair[0]), title(pair[1])], "middle_title": title(found["middle"]["verse"]) if found["middle"] else "",
                                 "odds": found["says"] if found["state"] == NONE else f"Luck alone builds a bridge between {lucky} of {tried} random pairs."}
    return out


def bare(packet):
    """Numbers of strength that stand without their odds. Empty when the Measurer did its work."""
    return [part["id"] for part in (*packet["links"], *filter(None, [packet.get("bridge")])) if not part.get("odds")]
