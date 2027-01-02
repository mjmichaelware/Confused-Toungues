// Which verse stands where along a side of the square, and the names beside it, so that nobody gets lost.

/** books as the book gives them, and gaps: the verse numbers the Greek edition leaves out. Gives the way from a place to a verse and back. */
export function places(books, gaps) {
  const out = [];
  let at = 0;
  for (const [code, name, plane, chapters] of books) {
    const starts = chapters.map((n) => (at += n) - n);
    out.push({ code, name, plane, starts, from: starts[0], to: at });
  }
  return {
    total: at, books: out,
    /** 64 -> "Gen.3.8" */
    ref(i) {
      const book = out.find((b) => i < b.to) ?? out.at(-1);
      let chapter = book.starts.length;
      while (book.starts[chapter - 1] > i) chapter -= 1;
      let verse = i - book.starts[chapter - 1] + 1;
      for (const gap of gaps[`${book.code}.${chapter}`] ?? []) if (gap <= verse) verse += 1;
      return `${book.code}.${chapter}.${verse}`;
    },
    /** "Gen.3.8" -> 64 */
    at(ref) {
      const [code, chapter, verse] = ref.split("."), book = out.find((b) => b.code === code);
      return book.starts[chapter - 1] + Number(verse) - 1 - (gaps[`${code}.${chapter}`] ?? []).filter((gap) => gap < verse).length;
    },
  };
}

/** What to write along one side: the places from..to are in view on a side this long. Books first, the longest stretch first; once a chapter is wide enough, chapters; then verses. */
export function marks(places, from, to, long, wide) {
  const by = long / (to - from), out = [], free = (at, room) => out.every((o) => Math.abs(o.at - at) >= (o.room + room) / 2 + 6);
  const add = (text, a, b, tiny = false) => {
    const start = Math.max(a, from), end = Math.min(b, to), room = wide(text);
    if (end <= start) return;
    const at = Math.min(Math.max(((start + end) / 2 - from) * by, room / 2), long - room / 2);
    if (free(at, room) && (!tiny || (b - a) * by >= room)) out.push({ text, at, room, a, b });
  };
  const seen = places.books.filter((b) => b.from < to && b.to > from).sort((a, b) => Math.min(b.to, to) - Math.max(b.from, from) - Math.min(a.to, to) + Math.max(a.from, from));
  const deep = seen.length && by * 26 > 90; // a chapter of common length is wide enough for its own name
  if (!deep) for (const book of seen) add(book.name, book.from, book.to);
  else {
    for (const book of seen) {
      book.starts.forEach((start, c) => {
        const end = book.starts[c + 1] ?? book.to;
        if (start < to && end > from) add(`${book.name} ${c + 1}`, start, end);
      });
    }
  }
  return out.length || !seen.length ? out : [{ text: seen[0].name, at: long / 2, room: wide(seen[0].name), a: seen[0].from, b: seen[0].to }]; // never a side with no name
}

/** Draw the names on both sides, and a fine line where each named stretch begins. */
export function names(pen, view, places, colors) {
  const { edge, long, x, y, by } = view, wide = (text) => pen.measureText(text).width;
  pen.font = colors.font;
  pen.textBaseline = "middle";
  pen.textAlign = "center";
  const across = marks(places, x, x + long / by, long, wide), down = marks(places, y, y + long / by, long, wide);
  pen.strokeStyle = colors.rule;
  pen.lineWidth = 1;
  pen.beginPath();
  for (const m of across) if (m.a > x) { const at = Math.round(edge + (m.a - x) * by) + 0.5; pen.moveTo(at, edge - 6); pen.lineTo(at, edge); }
  for (const m of down) if (m.a > y) { const at = Math.round(edge + (m.a - y) * by) + 0.5; pen.moveTo(edge - 6, at); pen.lineTo(edge, at); }
  pen.stroke();
  pen.fillStyle = colors.quiet;
  for (const m of across) pen.fillText(m.text, edge + m.at, edge / 2);
  for (const m of down) {
    pen.save();
    pen.translate(edge / 2, edge + m.at);
    pen.rotate(-Math.PI / 2);
    pen.fillText(m.text, 0, 0);
    pen.restore();
  }
  return { across, down };
}
