import { createFileRoute, Link } from "@tanstack/react-router";
import { useMemo, useState } from "react";
import { Rich } from "@/components/rich";
import { PageTitle, SearchBox, Shell } from "@/components/shell";
import { load } from "@/lib/load";

type Word = { id: string; title: string; entry: string; sound: string; verse: string };

export const Route = createFileRoute("/word")({
  loader: () => load<Word[]>("words.json"),
  component: Words,
});

function Words() {
  const words = Route.useLoaderData();
  const [q, setQ] = useState("");
  const query = q.trim().toLowerCase();
  const shown = useMemo(() => {
    if (!query) return words.slice(0, 40);
    return words
      .filter((word) => `${word.id} ${word.title} ${word.entry} ${word.sound} ${word.verse}`.toLowerCase().includes(query))
      .slice(0, 60);
  }, [query, words]);

  return (
    <Shell>
      <PageTitle
        kicker="One word"
        title="Eight hundred words"
        lede="Names are left out. The first word is the commonest. Counts come from one source, and another source may split a word differently."
      />
      <SearchBox value={q} onChange={setQ} label="Hebrew, sound, or English" />
      {!query ? <p className="mb-4 text-sm text-dim">The first forty. Search for the rest.</p> : null}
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
      {shown.length === 0 ? <p className="text-dim">No word matches. The gate stays shut.</p> : null}
    </Shell>
  );
}
