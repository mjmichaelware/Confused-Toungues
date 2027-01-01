import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { Rich } from "@/components/rich";
import { PageTitle, Shell } from "@/components/shell";
import { load } from "@/lib/load";

type Verse = { id: string; title: string; read: string; sound: string; new: string; kjv: string };

export const Route = createFileRoute("/graded")({
  loader: () => load<Verse[]>("graded.json"),
  component: Graded,
});

function Graded() {
  const verses = Route.useLoaderData();
  const [index, setIndex] = useState(0);
  const [open, setOpen] = useState(false);
  const verse = verses[index];
  if (!verse) return null;

  return (
    <Shell>
      <PageTitle
        kicker={`${verse.id} · ${index + 1} of ${verses.length}`}
        title={verse.title}
        lede="Read the Hebrew aloud, then the sound, then guess, then look. Chosen so a reader who knows the 120 commonest words meets few new ones."
      />
      <p className="font-serif text-4xl leading-snug" lang="he" dir="rtl">
        <Rich text={verse.read} />
      </p>
      <p className="mt-4 italic text-dim">{verse.sound}</p>
      <p className="mt-4 text-dim">
        <Rich text={verse.new} />
      </p>
      {open ? (
        <p className="mt-6 border-t border-line pt-4">{verse.kjv}</p>
      ) : (
        <button
          type="button"
          className="mt-8 min-h-12 border border-gold px-5 font-serif text-lg text-gold"
          onClick={() => setOpen(true)}
        >
          Show the English
        </button>
      )}
      <div className="mt-10 flex gap-3">
        <button
          type="button"
          className="min-h-12 flex-1 border border-line font-serif"
          onClick={() => {
            setIndex((n) => Math.max(0, n - 1));
            setOpen(false);
          }}
        >
          Previous
        </button>
        <button
          type="button"
          className="min-h-12 flex-1 border border-line font-serif"
          onClick={() => {
            setIndex((n) => Math.min(verses.length - 1, n + 1));
            setOpen(false);
          }}
        >
          Next
        </button>
      </div>
    </Shell>
  );
}
