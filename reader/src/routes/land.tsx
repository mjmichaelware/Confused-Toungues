import { createFileRoute } from "@tanstack/react-router";
import { useMemo, useState } from "react";
import { Rich } from "@/components/rich";
import { PageTitle, SearchBox, Shell } from "@/components/shell";
import { load } from "@/lib/load";

type LinkRow = { id: string; plane: string; text: string };

export const Route = createFileRoute("/land")({
  loader: () => load<LinkRow[]>("links.json"),
  component: Land,
});

function Land() {
  const links = Route.useLoaderData();
  const [q, setQ] = useState("");
  const [plane, setPlane] = useState<"all" | "L" | "N">("all");
  const [limit, setLimit] = useState(40);
  const query = q.trim().toLowerCase();
  const pool = useMemo(() => {
    return links
      .filter((link) => (plane === "all" ? true : link.id.startsWith(plane)))
      .filter((link) => !query || `${link.id} ${link.text}`.toLowerCase().includes(query));
  }, [links, plane, query]);
  const shown = pool.slice(0, limit);

  return (
    <Shell wide>
      <PageTitle
        kicker="The land"
        title="Where verses meet"
        lede="These are the strongest measured pairs in the book: 1,100 inside the Hebrew Bible, 500 through Greek into the New Testament. A pair that is not here is not declared empty."
      />
      <figure className="mb-8">
        <img
          src="/figures/square.png"
          alt="Square map of verse pairs. The diagonal is each book with itself. Bright blocks are passages told twice."
          className="w-full border border-line"
        />
        <figcaption className="mt-3 text-sm text-dim">
          26,144 pairs of 30 bits or more are lit in the book’s picture. One shared rare word is mostly luck. Three almost never are.
          The red in this book is for what chance explains. This picture does not color that share.
        </figcaption>
      </figure>
      <div className="mb-4 flex gap-2">
        {(
          [
            ["all", "Both"],
            ["L", "Hebrew"],
            ["N", "To the New Testament"],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            onClick={() => {
              setPlane(id);
              setLimit(40);
            }}
            className={`min-h-11 border px-3 font-serif ${plane === id ? "border-gold text-gold" : "border-line text-dim"}`}
          >
            {label}
          </button>
        ))}
      </div>
      <SearchBox
        value={q}
        onChange={(value) => {
          setQ(value);
          setLimit(40);
        }}
        label="A book, a verse, or a word"
      />
      <p className="mb-3 text-sm text-luck">
        {shown.length} of {pool.length} written in the book. Luck sits beside every score there. A pair that is missing is not called empty.
      </p>
      <ol>
        {shown.map((link) => (
          <li key={link.id} className="border-t border-line py-4">
            <p className="text-sm text-gold">{link.id}</p>
            <p className="mt-1">
              <Rich text={link.text} />
            </p>
          </li>
        ))}
      </ol>
      {shown.length < pool.length ? (
        <button
          type="button"
          className="mt-6 min-h-12 w-full border border-line font-serif text-lg"
          onClick={() => setLimit((n) => n + 40)}
        >
          Further
        </button>
      ) : null}
      {shown.length === 0 ? <p className="text-dim">No link in this cut matches.</p> : null}
    </Shell>
  );
}
