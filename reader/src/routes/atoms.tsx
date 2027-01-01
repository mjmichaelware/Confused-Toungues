import { createFileRoute } from "@tanstack/react-router";
import { useMemo, useState } from "react";
import { PageTitle, SearchBox, Shell } from "@/components/shell";
import { load } from "@/lib/load";

type Atom = {
  id: string;
  name: string;
  track: string;
  path: string;
  needs: string;
  why: string;
  build: string;
  watch: string;
  done: string;
};

export const Route = createFileRoute("/atoms")({
  loader: () => load<Atom[]>("atoms.json"),
  component: Atoms,
});

function Atoms() {
  const atoms = Route.useLoaderData();
  const [q, setQ] = useState("");
  const [open, setOpen] = useState<string | null>("S-001");
  const query = q.trim().toLowerCase();
  const shown = useMemo(() => {
    if (!query) return atoms;
    return atoms.filter((atom) =>
      `${atom.id} ${atom.name} ${atom.track} ${atom.path} ${atom.done}`.toLowerCase().includes(query),
    );
  }, [atoms, query]);

  return (
    <Shell>
      <PageTitle
        kicker="The build"
        title="Every atom"
        lede="Three hundred and fourteen. One file, one job, one test. This page is the list from the book, not a claim that each file has been written."
      />
      <SearchBox value={q} onChange={setQ} label="An atom, a file, or a test" />
      <ol>
        {shown.map((atom) => {
          const on = open === atom.id;
          return (
            <li key={atom.id} className="border-t border-line">
              <button type="button" className="w-full py-4 text-left" onClick={() => setOpen(on ? null : atom.id)}>
                <p className="text-sm text-gold">
                  {atom.id}
                  <span className="text-dim"> · {atom.track.replace(/^Track /, "")}</span>
                </p>
                <p className="font-serif text-2xl">{atom.name}</p>
              </button>
              {on ? (
                <div className="pb-5 text-dim">
                  <p className="text-paper">{atom.why}</p>
                  <p className="mt-3">{atom.path}</p>
                  <p className="mt-2">Needs {atom.needs || "nothing"}</p>
                  <p className="mt-2">{atom.build}</p>
                  <p className="mt-2 italic">Watch: {atom.watch}</p>
                  <p className="mt-3 text-gold">Done when {atom.done}</p>
                </div>
              ) : null}
            </li>
          );
        })}
      </ol>
    </Shell>
  );
}
