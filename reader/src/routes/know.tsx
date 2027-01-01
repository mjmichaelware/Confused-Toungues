import { createFileRoute } from "@tanstack/react-router";
import { PageTitle, Shell } from "@/components/shell";
import { load } from "@/lib/load";

type Bucket = { title: string; lines: string[] };

export const Route = createFileRoute("/know")({
  loader: () => load<Bucket[]>("ledger.json"),
  component: Know,
});

function Know() {
  const buckets = Route.useLoaderData();
  return (
    <Shell>
      <PageTitle
        kicker="How we know"
        title="The ledger"
        lede="This list should grow before it shrinks. Strike a line only when someone has looked."
      />
      <section className="mb-10 border-t border-line pt-4">
        <h2 className="font-serif text-2xl">Sources pinned in the book</h2>
        <ul className="mt-4 space-y-3 text-dim">
          <li>Hebrew text and tags: openscriptures/morphhb at db6c5c9b46b8f39346f10915ddb1a70dcd429901. Westminster Leningrad Codex, public domain; tags CC BY 4.0.</li>
          <li>Dictionary: openscriptures/HebrewLexicon at 21c9add13bc727d3a951361778e97e3ff7afd1ce. Strong 1890, public domain; files CC BY 4.0.</li>
          <li>Glosses: Clear-Bible/macula-hebrew at 47db250bd55d0d8577f2a94fba114ef16c35b23c. Hash 965cb0599beed2fe31283b615bcc369178141c0e718a66d97518d94309cfc124. CC BY 4.0.</li>
          <li>Greek: Clear-Bible/macula-greek at 8423afe47b9e8f24b7772e808af45c7159a6fe7e. Hash 7f71504fdee8659bdd9f85342e4103d645864c2851b8205915bb298f0c004cc5. CC BY 4.0, on the SBL Greek New Testament.</li>
          <li>English and Latin: seven1m/open-bibles at 3c3298f0e12b14f279c3080851e07745d8403d0a. King James and Clementine Vulgate, public domain.</li>
          <li>Cross-references: scrollmapper/bible_databases at 59b18c5af5845728c275d5b7178ad0d024172b1f, from OpenBible.info, CC BY. Every row appears twice there.</li>
        </ul>
      </section>
      {buckets.map((bucket) => (
        <section key={bucket.title} className="mb-8 border-t border-line pt-4">
          <h2 className="font-serif text-2xl">{bucket.title}</h2>
          <ul className="mt-3 space-y-3">
            {bucket.lines.map((line) => (
              <li key={line} className="text-dim">
                {line}
              </li>
            ))}
          </ul>
        </section>
      ))}
    </Shell>
  );
}
