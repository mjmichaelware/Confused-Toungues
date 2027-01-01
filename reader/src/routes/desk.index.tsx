import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useMemo, useState } from "react";
import { PageTitle, SearchBox, Shell } from "@/components/shell";
import { load, slug } from "@/lib/load";

type Claim = { id: string; title: string; group: string; say: string; passage: string };

export const Route = createFileRoute("/desk/")({
  loader: () => load<Claim[]>("claims.json"),
  component: Desk,
});

function Desk() {
  const claims = Route.useLoaderData();
  const [q, setQ] = useState("");
  useEffect(() => {
    const asked = new URLSearchParams(window.location.search).get("q");
    if (asked) setQ(asked);
  }, []);
  const query = q.trim().toLowerCase();
  const shown = useMemo(() => {
    if (!query) return claims;
    return claims.filter((claim) =>
      `${claim.id} ${claim.title} ${claim.say} ${claim.passage} ${claim.group}`.toLowerCase().includes(query),
    );
  }, [claims, query]);
  const groups = [...new Set(claims.map((claim) => claim.group))];

  return (
    <Shell>
      <PageTitle
        kicker="The answer desk"
        title="What someone said"
        lede="The verse opens first. Then what it says, what it does not say, what is still argued, and a way to say it."
      />
      <SearchBox value={q} onChange={setQ} label="Type what you were told" />
      {!query ? (
        <ul className="mb-8 space-y-2">
          {groups.map((group) => (
            <li key={group}>
              <a href={`#g-${slug(group)}`} className="italic text-dim">
                {group}
              </a>
            </li>
          ))}
        </ul>
      ) : (
        <p className="mb-4 text-sm text-dim">{shown.length} found</p>
      )}
      <ol>
        {shown.slice(0, query ? 80 : claims.length).map((claim, index) => {
          const prev = shown[index - 1];
          const head = !query && claim.group !== prev?.group;
          return (
            <li key={claim.id} id={head ? `g-${slug(claim.group)}` : undefined}>
              {head ? <h2 className="mt-10 mb-2 font-serif text-sm italic text-gold">{claim.group}</h2> : null}
              <Link to="/desk/$id" params={{ id: claim.id }} className="block border-t border-line py-4">
                <p className="text-sm text-dim">{claim.id}</p>
                <p className="font-serif text-2xl leading-snug text-paper">{claim.title}</p>
              </Link>
            </li>
          );
        })}
      </ol>
      {query && shown.length > 80 ? <p className="mt-4 text-dim">Showing 80. Narrow the words.</p> : null}
      {shown.length === 0 ? (
        <p className="text-dim">Nothing in the desk matches that. The verse may still be in the book under other words.</p>
      ) : null}
    </Shell>
  );
}
