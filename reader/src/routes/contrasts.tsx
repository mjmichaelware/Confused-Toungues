import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { Rich } from "@/components/rich";
import { PageTitle, Shell } from "@/components/shell";
import { load } from "@/lib/load";

type Contrast = { id: string; pair: string; mark: string; shows: string };

export const Route = createFileRoute("/contrasts")({
  loader: () => load<Contrast[]>("contrasts.json"),
  component: Contrasts,
});

function Contrasts() {
  const rows = Route.useLoaderData();
  const [index, setIndex] = useState(0);
  const [open, setOpen] = useState(false);
  const row = rows[index];
  if (!row) return null;

  return (
    <Shell>
      <PageTitle
        kicker={`${row.id} · ${index + 1} of ${rows.length}`}
        title="What differs"
        lede="Cover the right side. Say what differs. Then look."
      />
      <p className="font-serif text-3xl leading-snug">
        <Rich text={row.pair} />
      </p>
      {open ? (
        <div className="mt-8 border-t border-gold pt-4">
          <p>
            <span className="italic text-gold">Mark </span>
            <Rich text={row.mark} />
          </p>
          <p className="mt-3">
            <span className="italic text-gold">Shows </span>
            <Rich text={row.shows} />
          </p>
        </div>
      ) : (
        <button
          type="button"
          className="mt-8 min-h-12 border border-gold px-5 font-serif text-lg text-gold"
          onClick={() => setOpen(true)}
        >
          Show the mark
        </button>
      )}
      <div className="mt-10 flex gap-3">
        <button
          type="button"
          className="min-h-12 flex-1 border border-line font-serif text-lg"
          onClick={() => {
            setIndex((n) => (n + rows.length - 1) % rows.length);
            setOpen(false);
          }}
        >
          Previous
        </button>
        <button
          type="button"
          className="min-h-12 flex-1 border border-line font-serif text-lg"
          onClick={() => {
            setIndex((n) => (n + 1) % rows.length);
            setOpen(false);
          }}
        >
          Next
        </button>
      </div>
    </Shell>
  );
}
