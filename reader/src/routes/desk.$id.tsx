import { createFileRoute, Link } from "@tanstack/react-router";
import { Rich } from "@/components/rich";
import { PageTitle, Shell, Neighbors, type Step } from "@/components/shell";
import { load } from "@/lib/load";

type Claim = {
  id: string;
  title: string;
  group: string;
  passage: string;
  kjv: string;
  also: string[];
  words: string[];
  says: string;
  doesNot: string;
  argued: string;
  say: string;
};

export const Route = createFileRoute("/desk/$id")({
  loader: async ({ params }) => {
    const claims = await load<Claim[]>("claims.json");
    const index = claims.findIndex((item) => item.id === params.id);
    if (index < 0) throw new Error(`No answer ${params.id}`);
    const step = (item?: Claim): Step | null => (item ? { id: item.id, title: item.title } : null);
    return { claim: claims[index], prev: step(claims[index - 1]), next: step(claims[index + 1]) };
  },
  component: ClaimPage,
});

function Block({ label, text, tone = "paper" }: { label: string; text: string; tone?: "paper" | "dim" }) {
  if (!text) return null;
  return (
    <section className="border-t border-line py-5">
      <h2 className="text-sm italic text-gold">{label}</h2>
      <p className={`mt-2 ${tone === "dim" ? "text-dim" : "text-paper"}`}>
        <Rich text={text} />
      </p>
    </section>
  );
}

function ClaimPage() {
  const { claim, prev, next } = Route.useLoaderData();
  return (
    <Shell>
      <Link to="/desk" className="mb-6 inline-block text-sm italic text-gold">
        The desk
      </Link>
      <PageTitle kicker={`${claim.id} · ${claim.group}`} title={claim.title} />
      <Block label="The words" text={claim.passage} />
      <Block label="King James" text={claim.kjv} tone="dim" />
      {claim.also.map((line) => (
        <Block key={line} label="Also" text={line} tone="dim" />
      ))}
      <Block label="What they say" text={claim.says} />
      <Block label="What they do not say" text={claim.doesNot} />
      <Block label="What is still argued" text={claim.argued} />
      <Block label="Say it" text={claim.say} />
      {claim.words.length > 0 ? (
        <section className="border-t border-line py-5">
          <h2 className="text-sm italic text-gold">The words, counted</h2>
          <ul className="mt-3 space-y-3">
            {claim.words.map((word) => (
              <li key={word} className="text-dim">
                <Rich text={word} />
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      <Neighbors kind="desk" prev={prev} next={next} />
    </Shell>
  );
}
