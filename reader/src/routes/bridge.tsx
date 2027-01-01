import { createFileRoute } from "@tanstack/react-router";
import { useMemo, useState } from "react";
import { Rich } from "@/components/rich";
import { PageTitle, Shell } from "@/components/shell";
import { load } from "@/lib/load";

type Bridge = {
  id: string;
  title: string;
  why: string;
  from: string;
  to: string;
  direct: string;
  via: string;
  middle: string;
  else: string;
};

export const Route = createFileRoute("/bridge")({
  loader: () => load<Bridge[]>("bridges.json"),
  component: BridgePage,
});

function BridgePage() {
  const bridges = Route.useLoaderData();
  const [a, setA] = useState("Genesis 3:16");
  const [b, setB] = useState("Genesis 4:7");
  const left = a.trim().toLowerCase();
  const right = b.trim().toLowerCase();
  const hits = useMemo(() => {
    if (!left || !right) return [];
    return bridges.filter((bridge) => {
      const hay = `${bridge.title} ${bridge.from} ${bridge.to}`.toLowerCase();
      return hay.includes(left) && hay.includes(right);
    });
  }, [bridges, left, right]);

  return (
    <Shell>
      <PageTitle
        kicker="Two verses"
        title="A bridge, or none written"
        lede="These thirty are the bridges the book writes out. If your pair is not among them, this copy will not invent a score."
      />
      <div className="mb-8 grid gap-4">
        <label className="block">
          <span className="text-sm italic text-dim">First verse</span>
          <input
            value={a}
            onChange={(event) => setA(event.target.value)}
            className="mt-1 w-full border-b border-line bg-transparent py-2 font-serif text-xl outline-none"
          />
        </label>
        <label className="block">
          <span className="text-sm italic text-dim">Second verse</span>
          <input
            value={b}
            onChange={(event) => setB(event.target.value)}
            className="mt-1 w-full border-b border-line bg-transparent py-2 font-serif text-xl outline-none"
          />
        </label>
      </div>
      {hits.length === 0 ? (
        <p className="border border-line p-4 text-dim">
          Nothing written here joins those two. That is not a measurement of the whole Bible. The book’s own floor, two telling words and 24 bits, is not rerun on this page.
        </p>
      ) : (
        hits.map((bridge) => (
          <article key={bridge.id} className="mb-8 border-t border-gold pt-4">
            <h2 className="font-serif text-2xl">
              <Rich text={`${bridge.id} ${bridge.title}`} />
            </h2>
            <p className="mt-3 italic text-dim">{bridge.why}</p>
            <p className="mt-4">
              <Rich text={bridge.from} />
            </p>
            <p className="mt-3">
              <Rich text={bridge.to} />
            </p>
            {bridge.direct ? (
              <p className="mt-4 text-gold">
                <Rich text={bridge.direct} />
              </p>
            ) : null}
            {bridge.via ? (
              <p className="mt-3">
                <span className="italic text-dim">By way of </span>
                <Rich text={bridge.via} />
              </p>
            ) : null}
            {bridge.middle ? <p className="mt-3 text-dim">{bridge.middle}</p> : null}
            {bridge.else ? <p className="mt-3 text-luck">{bridge.else}</p> : null}
          </article>
        ))
      )}
      <h2 className="mt-12 mb-4 font-serif text-sm italic text-gold">All thirty</h2>
      <ul>
        {bridges.map((bridge) => (
          <li key={bridge.id} className="border-t border-line py-3">
            <button
              type="button"
              className="text-left font-serif text-xl"
              onClick={() => {
                const [one, two] = bridge.title.split(" and ");
                if (one && two) {
                  setA(one);
                  setB(two);
                }
              }}
            >
              <Rich text={`${bridge.id}  ${bridge.title}`} />
            </button>
          </li>
        ))}
      </ul>
    </Shell>
  );
}
