import { createFileRoute } from "@tanstack/react-router";
import { Rich } from "@/components/rich";
import { PageTitle, Shell } from "@/components/shell";
import { load } from "@/lib/load";

type Bridge = { id: string; title: string; why: string; direct: string; via: string; from: string; to: string };

export const Route = createFileRoute("/visions")({
  loader: () => load<Bridge[]>("bridges.json"),
  component: Visions,
});

const KEEP = new Set(["BR-10", "BR-11", "BR-12", "BR-13"]);

function Visions() {
  const bridges = Route.useLoaderData().filter((bridge) => KEEP.has(bridge.id));
  return (
    <Shell>
      <PageTitle
        kicker="The visions"
        title="Ezekiel and Revelation"
        lede="Threads between shared words. Nothing else is said."
      />
      <figure>
        <img
          src="/figures/ezekiel.png"
          alt="Ezekiel across, Revelation down. Dots are links of 35 bits or more. A cluster sits at Ezekiel 1 and Revelation 4."
          className="w-full border border-line bg-ink"
        />
        <figcaption className="mt-3 text-sm text-dim">
          Ezekiel across, Revelation down, numbers are chapters. 80 links of 35 bits or more. The cluster at the upper left is the throne. The row at the lower right is the measured city.
        </figcaption>
      </figure>
      <div className="mt-10 space-y-8">
        {bridges.map((bridge) => (
          <article key={bridge.id} className="border-t border-line pt-4">
            <h2 className="font-serif text-2xl">
              <Rich text={bridge.title} />
            </h2>
            <p className="mt-2 italic text-dim">{bridge.why}</p>
            {bridge.direct ? (
              <p className="mt-3 text-greek">
                <Rich text={bridge.direct} />
              </p>
            ) : null}
            {bridge.via ? (
              <p className="mt-3 text-dim">
                <Rich text={bridge.via} />
              </p>
            ) : null}
          </article>
        ))}
      </div>
    </Shell>
  );
}
