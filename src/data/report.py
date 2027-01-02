"""One page that says where everything came from: names, commits, hashes, licences, counts."""

import html

from src.data.fetch import PINS, home

WHAT = {
    "openscriptures/morphhb": "The Hebrew text, word numbers, grammar tags and chant marks",
    "openscriptures/HebrewLexicon": "Strong's 1890 Hebrew dictionary",
    "Clear-Bible/macula-hebrew": "A gloss and a Greek partner for each Hebrew word",
    "Clear-Bible/macula-greek": "The Greek New Testament, tagged",
    "seven1m/open-bibles": "Five English Bibles and the Clementine Vulgate",
    "scrollmapper/bible_databases": "The public cross-reference list",
    "openbibleinfo/Bible-Geocoding-Data": "Where the places were, and how sure anyone is, from OpenBible.info. Points only, without its outlines",
}

# Read by hand for the notes on where the old copies differ. Nothing is downloaded from these, and a short quotation stands beside each note.
CONSULTED = (("LogosBible/SBLGNT", "489e9591fcb25c7d13c953247376aec4e3b5f431", "The list of readings in the SBL Greek New Testament, by the Society of Biblical Literature and Logos Bible Software", "CC BY 4.0"),
             ("STEPBible/STEPBible-Data", "5de0a47f35f0fc13dfe1430d104e5db8a4285f9c", "Which editions have which words, by Tyndale House, Cambridge, at STEPBible.org", "CC BY 4.0"))


def sources():
    """Repository -> what it gives, commit, licences and files, in the order of the pins."""
    out = {}
    for row in PINS:
        entry = out.setdefault(row["repository"], {"what": WHAT[row["repository"]], "commit": row["commit"], "licences": [], "files": []})
        if not row.get("licence"):
            raise ValueError(f"{row['path']} has no licence line")
        if row["licence"] not in entry["licences"]:
            entry["licences"].append(row["licence"])
        entry["files"].append((row["path"], row["bytes"], row["sha256"]))
    return out


def page(counts):
    say = html.escape
    parts = ["<!DOCTYPE html>", '<html lang="en">', "<head>", '<meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1">',
             "<title>Where it all came from</title>", "</head>", "<body>", "<h1>Where it all came from</h1>",
             "<p>Each file was fetched at one fixed version and checked byte for byte before it was read.</p>", "<h2>Counts</h2>", "<table>"]
    parts += [f"<tr><th scope=\"row\">{say(name)}</th><td>{value:,}</td></tr>" for name, value in counts.items()]
    parts.append("</table>")
    for name, entry in sources().items():
        parts += [f"<h2>{say(entry['what'])}</h2>", f"<p>{say(name)}, version <code>{entry['commit']}</code>. Licence: {say('; '.join(entry['licences']))}.</p>",
                  "<table>"]
        parts += [f"<tr><td>{say(path)}</td><td>{size:,} bytes</td><td><code>{digest}</code></td></tr>" for path, size, digest in entry["files"]]
        parts.append("</table>")
    parts.append("<h2>Read for the notes on the old copies</h2>")
    parts += [f"<p>{say(what)}. {say(name)}, version <code>{commit}</code>. Licence: {say(licence)}.</p>" for name, commit, what, licence in CONSULTED]
    return "\n".join(parts + ["</body>", "</html>", ""])


def write(counts):
    dest = home() / "sources.html"
    dest.write_text(page(counts), encoding="utf-8")
    return dest
