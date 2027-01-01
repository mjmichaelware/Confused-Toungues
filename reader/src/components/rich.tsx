const HEBREW =
  /[\u0590-\u05FF\uFB1D-\uFB4F]+(?:[־\u0590-\u05FF\uFB1D-\uFB4F]+[\u0590-\u05FF\uFB1D-\uFB4F]+)*/g;
const GREEK =
  /[\u0370-\u03FF\u1F00-\u1FFF]+(?:[\u0370-\u03FF\u1F00-\u1FFF]+[\u0370-\u03FF\u1F00-\u1FFF]+)*/g;

type Run = { kind: "text" | "he" | "el"; text: string };

function runs(text: string): Run[] {
  const marks: Run[] = [];
  const taken: Array<[number, number, "he" | "el"]> = [];
  for (const match of text.matchAll(HEBREW)) {
    taken.push([match.index ?? 0, (match.index ?? 0) + match[0].length, "he"]);
  }
  for (const match of text.matchAll(GREEK)) {
    const start = match.index ?? 0;
    const end = start + match[0].length;
    if (!taken.some(([a, b]) => start < b && end > a)) taken.push([start, end, "el"]);
  }
  taken.sort((a, b) => a[0] - b[0]);
  let cursor = 0;
  for (const [start, end, kind] of taken) {
    if (start > cursor) marks.push({ kind: "text", text: text.slice(cursor, start) });
    marks.push({ kind, text: text.slice(start, end) });
    cursor = end;
  }
  if (cursor < text.length) marks.push({ kind: "text", text: text.slice(cursor) });
  return marks;
}

export function Rich({ text, className = "" }: { text: string; className?: string }) {
  if (!text) return null;
  return (
    <span className={className}>
      {runs(text).map((run, i) =>
        run.kind === "he" ? (
          <bdi key={i} lang="he" dir="rtl" className="hebrew">
            {run.text}
          </bdi>
        ) : run.kind === "el" ? (
          <span key={i} lang="el" className="text-greek">
            {run.text}
          </span>
        ) : (
          <span key={i}>{run.text}</span>
        ),
      )}
    </span>
  );
}
