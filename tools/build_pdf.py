"""Make the designed PDF: HTML from the finished lines, printed by Chromium, then joined, numbered and given a clickable contents."""
import html, io, json, os, re, subprocess
from pathlib import Path
from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link
from pypdf.generic import Fit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
import figures
from build_book import NAME, OUT, ROOT, gather, tally, words

TMP = Path(os.environ["CT_DATA"]) / "pdf"
FONTS = Path(os.environ["CT_DATA"])
MM = 72 / 25.4
W, H = 148 * MM, 210 * MM
CHUNK = 9000
HEB = re.compile(r"[\u0590-\u05ff\ufb1d-\ufb4f]+(?:[ \u05be]+[\u0590-\u05ff\ufb1d-\ufb4f]+)*")
KEY = re.compile(r"([A-Z0-9][A-Z0-9 ,'&/().-]{0,60}): (.*)", re.S)


def faces():
    """One family for each script file; the browser falls through them letter by letter."""
    f, out = FONTS / "f", []
    for fam, pkg, part, weights in (("Garamond", "eb-garamond", "latin", "400-normal 500-normal 600-normal 400-italic 500-italic"), ("GaramondX", "eb-garamond", "latin-ext", "400-normal 500-normal 600-normal 400-italic"),
                                    ("GaramondK", "eb-garamond", "greek", "400-normal 500-normal"), ("GaramondP", "eb-garamond", "greek-ext", "400-normal 500-normal"), ("Frank", "frank-ruhl-libre", "hebrew", "400-normal 500-normal")):
        for w in weights.split():
            n, st = w.split("-")
            p = f / pkg / "files" / f"{pkg}-{part}-{w}.woff2"
            assert p.exists(), p
            out.append(f"@font-face{{font-family:'{fam}';font-weight:{n};font-style:{st};src:url('file://{p}')}}")
    return "".join(out)


def inline(s):
    return HEB.sub(lambda m: f'<bdi lang="he" dir="rtl">{m.group()}</bdi>', html.escape(s, quote=False))


def body(lines, prose=False):
    out, table = [], []

    def close():
        if table:
            head, *rest = table
            out.append("<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead>" + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rest) + "</table>")
            table.clear()
    for x in lines:
        if x.startswith("| "):
            table.append([c.strip() for c in x.strip("| ").split(" | ")])
            continue
        close()
        h = re.match(r"(#{1,4}) (.*)", x)
        if h:
            n = len(h.group(1))
            out.append(f"<h{n}>{inline(h.group(2))}</h{n}>")
        elif x.startswith("<figure"):
            out.append(x)
        elif x.startswith("- "):
            out.append(f'<p class="li">{inline(x[2:])}</p>')
        elif KEY.fullmatch(x):
            k, v = KEY.fullmatch(x).groups()
            v = re.sub(r"(?<=[.;] )([A-Z][A-Z ]{3,20}):", r'<b class="k">\1</b>', inline(v))
            out.append(f'<p><b class="k">{inline(k)}</b> {v}</p>')
        else:
            out.append(f'<p class="prose">{inline(x)}</p>')
    close()
    return "".join(out)


def chunks(lines):
    """Cut before a ## or ### heading once a piece is big enough."""
    out, now, n = [], [], 0
    for x in lines:
        if n > CHUNK and re.match(r"#{1,3} ", x):
            out.append(now)
            now, n = [], 0
        now.append(x)
        n += len(x.split())
    return out + [now]


def bars(title, real, luck):
    top = max(real, luck)
    row = lambda c, name, v: f'<div class="bar {c}"><span>{name}</span><div><u style="width:{70 * v / top:.1f}%"></u>{v:,.0f}</div></div>'
    return f"<div><div class='t'>{title}</div>{row('real', 'text', real)}{row('luck', 'luck', luck)}</div>"


def drawings():
    """Heading -> figure placed at the end of that section."""
    m, l = (json.loads((ROOT / "book" / f).read_text()) for f in ("measured.json", "measured_links.json"))
    e, img = figures.edges(), lambda n: f"file://{figures.OUT / n}"
    names = dict(Gen="Genesis", Exod="Exodus", Lev="Leviticus", Num="Numbers", Deut="Deuteronomy", Judg="Judges", **{"1Sam": "Samuel", "1Kgs": "Kings", "1Chr": "Chronicles"}, Job="Job", Ps="Psalms", Prov="Proverbs", Isa="Isaiah", Jer="Jeremiah", Ezek="Ezekiel", Matt="Matthew", Luke="Luke", Acts="Acts", Rom="Romans", Heb="Hebrews")
    side = "".join(f'<span style="top:{50 * sum(e[b]):.2f}%">{n}</span>' for b, n in names.items())
    square = f'<figure><div class="map"><img src="{img("square.png")}">{side}</div><figcaption>The whole square. Every pair of verses has a place; {SHOWN[0]:,} pairs of 30 bits or more are lit, and the rest are dark. ' \
             'The diagonal is each book talking to itself. The bright squares near the top are the tent in Exodus, told once as orders and once as work. The thin streak right of Kings is Chronicles telling it again. The rungs at the lower right are Matthew, Mark and Luke. Aramaic verses are left out.</figcaption></figure>'
    marks = "".join(f'<i style="left:{x:.1f}%">{n}</i>' for n, x in chapter_marks("Ezek", (1, 10, 20, 30, 40, 47)))
    rows = "".join(f'<span style="top:{y:.1f}%">{n}</span>' for n, y in chapter_marks("Rev", (1, 4, 9, 14, 18, 21)))
    ez = f'<figure><div class="map" style="margin-bottom:5mm"><img src="{img("ezekiel_revelation.png")}">{rows}{marks}</div><figcaption>Ezekiel across, Revelation down, numbers are chapters. {SHOWN[1]} links of 35 bits or more. The cluster at the upper left is Ezekiel 1 and Revelation 4, the throne. The row at the lower right is the measured city.</figcaption></figure>'
    n, a = m["links"]["no_names"], l["across"]["45"]
    pair = '<figure><div class="pairs">' + bars("Verse pairs in the Hebrew Bible sharing three or more rare words", n["real"][2], n["inside_book"][2][1]) + bars("Hebrew verses tied to New Testament verses at 45 bits or more", a["real"], a["shuffled"]) + "</div>" \
        "<figcaption>Gold is the text as it stands. Gray is the same text with its words dealt out again at random inside each book. Each panel has its own scale.</figcaption></figure>"
    par = '<figure><div class="pairs">' + bars("Verses repeating three words in step", l["same_order"]["real"], l["same_order"]["shuffled"]) + bars("Verses turning three words around", l["deep_mirrors"]["real"], l["deep_mirrors"]["shuffled"]) + "</div><figcaption>In step is twice as common as luck would make it. Turned around is rarer than luck would make it.</figcaption></figure>"
    c = lambda h, t: f'<span>{inline(h)}<small>{t}</small></span>'
    tree = '<figure><div class="tree"><div>' + c("בְּרֵאשִׁית בָּרָא אֱלֹהִים אֵת הַשָּׁמַיִם וְאֵת הָאָרֶץ", "the verse") + '</div><div style="grid-template-columns:1fr 1fr">' + c("בְּרֵאשִׁית בָּרָא אֱלֹהִים", "in beginning, God created") + c("אֵת הַשָּׁמַיִם וְאֵת הָאָרֶץ", "the sky and the land") \
        + '</div><div style="grid-template-columns:1fr 1.4fr 1.2fr 1.2fr">' + c("בְּרֵאשִׁית", "in beginning") + c("בָּרָא אֱלֹהִים", "God created") + c("אֵת הַשָּׁמַיִם", "the sky") + c("וְאֵת הָאָרֶץ", "and the land") \
        + "</div></div><figcaption>Genesis 1:1 cut in two by the scribes' marks, and each half cut in two again. Read from right to left.</figcaption></figure>"
    return {"## What a link is": pair, "## How to show 483 million of anything": (1, square), "## Everything is split in two": tree, "## Parallel, and mirror": par, "## Ezekiel to John": ez}


def chapter_marks(book, which):
    old, new, at = figures.order()
    rs = [r for r in old + new if r.startswith(book + ".")]
    return [(c, 100 * next(i for i, r in enumerate(rs) if r.split(".")[1] == str(c)) / len(rs)) for c in which]


def with_figures(lines, figs):
    """A figure goes at the end of its section, or after the paragraph whose number comes with it."""
    out, due, left = [], None, 0
    for x in [*lines, "# end"]:
        if due and (left == 0 or x.startswith(("# ", "## "))):
            out.append(due)
            due = None
        left -= 1
        if x in figs:
            left, due = figs[x] if isinstance(figs[x], tuple) else (999, figs[x])
        if x != "# end":
            out.append(x)
    return out


def write(name, inner):
    f = TMP / f"{name}.html"
    f.write_text(f"<!doctype html><html lang=en><meta charset=utf-8><title>Hebrew Book of Knowledge</title><style>{faces()}{(ROOT / 'tools' / 'book.css').read_text()}</style><body>{inner}</body></html>")
    return f


def pages(parts):
    """Write every HTML file. Returns [(part index, file, is divider)]."""
    t, out, figs = tally(parts), [], drawings()
    stat = "".join(f"<div><b>{v:,}</b>{n}</div>" for v, n in ((t["words"], "words"), (t["lessons"], "lessons"), (t["claims"], "answers"), (t["atoms"], "build atoms"), (t["word_pages"] + t["chapters"], "word and chapter pages")))
    verse = "וַיַּבְדֵּל אֱלֹהִים בֵּין הָאוֹר וּבֵין הַחֹשֶׁךְ"
    cover = f'<div class="full cover"><img src="file://{figures.OUT / "square.png"}"><div class="fade"></div><h1>Hebrew Book of Knowledge</h1><p class="verse">{inline(verse)}<br>And God divided the light from the darkness. Genesis 1:4</p><div class="stats">{stat}</div></div>'
    out.append((-1, write("000", cover), True))
    for i, (k, title, line, _, how, lines) in enumerate(parts):
        d = f'<div class="full part"><div class="letter">{k}</div><h1>{inline(title)}</h1><p class="line">{line}</p><p class="how">{words(lines):,} words, {how}</p></div>'
        out.append((i, write(f"{i + 1:03d}_0", d), True))
        for j, c in enumerate(chunks(with_figures(lines, figs)), 1):
            out.append((i, write(f"{i + 1:03d}_{j:02d}", body(c)), False))
    return out


def plain(s):
    return re.sub(r"\s+", " ", re.sub(r"[^\x20-\x7e\u00a0-\u024f\u2019\u02bc]", "", s)).strip(" :,")


def flat(outline, reader, depth=1):
    for x in outline:
        if isinstance(x, list):
            yield from flat(x, reader, depth + 1)
        else:
            yield depth, x.title, reader.get_destination_page_number(x)


def headings(f):
    """(depth, title) as written. The printed outline repeats a title when its heading meets a page edge."""
    return [(int(n), html.unescape(re.sub(r"<[^>]+>", "", t))) for n, t in re.findall(r"<h([1-4])>(.*?)</h", f.read_text().split("<body>")[1])]


def join(files, parts):
    for n, f in (("G", "eb-garamond-latin-400-normal"), ("GI", "eb-garamond-latin-400-italic"), ("GM", "eb-garamond-latin-500-normal")):
        pdfmetrics.registerFont(TTFont(n, FONTS / "ttf" / f"{f}.ttf"))
    body_, heads, starts = [], [], {}
    for i, f, divider in files:
        r = PdfReader(f.with_suffix(".pdf"))
        at = len(body_)
        if divider:
            starts[i] = at
        else:
            marks = list(flat(r.outline, r))
            ds = headings(f)
            assert len(ds) == len(marks), (f.name, len(ds), len(marks))
            heads += [(d, t, at + p, i) for (d, t), (_, _, p) in zip(ds, marks)]
        body_ += [(p, i, divider) for p in r.pages]
    toc = []
    for i, p in enumerate(parts):
        toc.append((0, f"{p[0]}", p[1], starts[i]))
        sub = [(t, at) for d, t, at, j in heads if j == i and d in (2, 3) and not (p[0] in "DFG" and d == 3) and not (p[0] == "C" and d == 3)]
        toc += [(1, "", plain(t), at) for t, at in sub]
    per = 41
    extra = (sum(1.7 if d == 0 else 1 for d, *_ in toc) + 4) // per + 1
    return compose(body_, heads, toc, starts, parts, int(extra), per)


def compose(body_, heads, toc, starts, parts, extra, per):
    shift = lambda at: at + (extra if at > 0 else 0)
    buf, links = io.BytesIO(), []
    c = canvas.Canvas(buf, pagesize=(W, H))
    paper = lambda: (c.setFillColorRGB(.992, .98, .953), c.rect(0, 0, W, H, stroke=0, fill=1))
    paper()
    c.setFillColorRGB(.29, .21, .06); c.setFont("GM", 21); c.drawString(15 * MM, H - 26 * MM, "Contents")
    y, n = H - 38 * MM, 1
    step = 4.35 * MM
    for d, k, t, at in toc:
        if d == 0:
            y -= 2.2 * MM
        if y < 17 * MM:
            c.showPage(); paper(); n += 1; y = H - 20 * MM
        c.setFillColorRGB(.54, .37, .06) if d == 0 else c.setFillColorRGB(.13, .11, .09)
        x = 15 * MM if d == 0 else 23 * MM
        if d == 0:
            c.setFont("GM", 11.5); c.drawString(x, y, k); c.setFillColorRGB(.13, .11, .09); c.drawString(23 * MM, y, t)
        else:
            c.setFont("G", 9.8); c.drawString(x, y, t if len(t) < 74 else t[:72].rsplit(" ", 1)[0] + " ...")
        c.setFont("G", 9.8); c.drawRightString(W - 13 * MM, y, f"{shift(at) + 1}")
        links.append((n, (15 * MM, y - 1.2 * MM, W - 13 * MM, y + 3.2 * MM), shift(at)))
        y -= step * (1.15 if d == 0 else 1)
    c.showPage()
    while n < extra:
        paper(); c.showPage(); n += 1
    assert n == extra, (n, extra)
    guide, now = {}, {}
    for d, t, at, i in heads:
        if d >= 2:
            now.setdefault(at, t)
            guide[at] = t
    last = ""
    for at, (_, i, divider) in enumerate(body_):
        if divider:
            last = ""
            c.setFillColorRGB(.0706, .0627, .0549); c.rect(0, 0, W, H, stroke=0, fill=1)
            c.showPage()
            continue
        first, last = now.get(at, last), guide.get(at, last)
        paper()
        c.setFillColorRGB(.42, .36, .27); c.setFont("GI", 8.6)
        c.drawString(15 * MM, H - 11 * MM, parts[i][1]); g = plain(first)
        c.drawRightString(W - 13 * MM, H - 11 * MM, g if len(g) < 56 else g[:54].rsplit(" ", 1)[0] + " ...")
        c.setFont("G", 9); c.drawCentredString(W / 2 + MM, 8 * MM, str(shift(at) + 1))
        c.showPage()
    c.save()
    under = PdfReader(buf)
    w = PdfWriter()
    for at, (p, i, divider) in enumerate(body_):
        p.merge_page(under.pages[extra + at], over=False)
        w.add_page(p).compress_content_streams()
        if at == 0:
            for k in range(extra):
                w.add_page(under.pages[k])
    for n, rect, to in links:
        w.add_annotation(n, Link(rect=rect, border=[0, 0, 0], target_page_index=to, fit=Fit.fit()))
    w.add_outline_item("Contents", 1)
    node = {i: w.add_outline_item(f"{parts[i][0]}  {parts[i][1]}", shift(at)) for i, at in starts.items() if i >= 0}
    sec = {}
    for d, t, at, i in heads:
        if d in (1, 2, 3):
            sec[i] = w.add_outline_item(plain(t), shift(at), parent=node[i]) if d > 1 else sec.get(i)
        elif plain(t):
            w.add_outline_item(plain(t), shift(at), parent=sec.get(i) or node[i])
    w.add_metadata({"/Title": "Hebrew Book of Knowledge"})
    w.compress_identical_objects()
    OUT.mkdir(exist_ok=True)
    w.write(OUT / f"{NAME}.pdf")
    return len(w.pages)


if __name__ == "__main__":
    TMP.mkdir(exist_ok=True)
    for f in TMP.glob("*"):
        f.unlink()
    SHOWN = (figures.draw()[0], figures.close_up()[0])
    parts, bad = gather()
    assert not bad, bad
    files = pages(parts)
    (TMP / "list.txt").write_text("\n".join(str(f) for _, f, _ in files))
    subprocess.run(["node", str(ROOT / "tools" / "print.cjs"), str(TMP / "list.txt")], check=True)
    print(join(files, parts), "pages", f"{(OUT / f'{NAME}.pdf').stat().st_size / 1e6:.1f} MB")
