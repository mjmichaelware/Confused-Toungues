import { createFileRoute, Link } from "@tanstack/react-router";
import { useMemo, useState } from "react";
import { Rich } from "@/components/rich";
import { PageTitle, SearchBox, Shell } from "@/components/shell";
import { load } from "@/lib/load";

type Word = { id: string; title: string; entry: string; sound: string; verse: string };

export const Route = createFileRoute("/word/")({
  loader: () => load<Word[]>("words.json"),
  component: Words,
});

function Words() {
  const words = Route.useLoaderData();
  const [q, setQ] = useState("");
  const [limit, setLimit] = useState(40);
  const query = q.trim().toLowerCase();
  const pool = useMemo(() => {
    if (!query) return words;
    return words.filter((word) =>
      `${word.id} ${word.title} ${word.entry} ${word.sound} ${word.verse}`.toLowerCase().includes(query),
    );
  }, [query, words]);
  const shown = pool.slice(0, limit);

  return (
    <Shell>
      <PageTitle
        kicker="One word"
        title="Eight hundred words"
        lede="Names are left out. The first word is the commonest. Counts come from one source, and another source may split a word differently."
      />
      <SearchBox
        value={q}
        onChange={(value) => {
          setQ(value);
          setLimit(40);
        }}
        label="Hebrew, sound, or English"
      />
      <p className="mb-4 text-sm text-dim">
        {shown.length} of {pool.length}
        {query ? " that match" : ""}.
      </p>
      <ol>
        {shown.map((word) => (
          <li key={word.id} className="border-t border-line">
            <Link to="/word/$id" params={{ id: word.id }} className="block py-4">
              <p className="text-sm text-dim">{word.id}</p>
              <p className="font-serif text-2xl text-paper">
                <Rich text={word.title} />
              </p>
              <p className="text-sm text-dim">{word.entry}</p>
            </Link>
          </li>
        ))}
      </ol>
      {shown.length < pool.length ? (
        <button
          type="button"
          className="mt-6 min-h-12 w-full border border-line font-serif text-lg text-paper"
          onClick={() => setLimit((n) => n + 40)}
        >
          Further
        </button>
      ) : null}
      {shown.length === 0 ? <p className="text-dim">No word matches. The gate stays shut.</p> : null}
    </Shell>
  );
}
