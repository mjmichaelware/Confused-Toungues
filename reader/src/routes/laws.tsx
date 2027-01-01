import { createFileRoute } from "@tanstack/react-router";
import { Rich } from "@/components/rich";
import { PageTitle, Shell } from "@/components/shell";
import { load } from "@/lib/load";

type Law = { id: string; title: string; says: string; text: string; app: string; test: string };

export const Route = createFileRoute("/laws")({
  loader: () => load<Law[]>("laws.json"),
  component: Laws,
});

function Laws() {
  const laws = Route.useLoaderData();
  return (
    <Shell>
      <PageTitle
        kicker="The ontology as rules"
        title="Twenty-six laws"
        lede="A thing is known by its boundary with what it is not. A law with no test is only a mood."
      />
      <ol className="space-y-10">
        {laws.map((law) => (
          <li key={law.id} className="border-t border-line pt-5">
            <p className="text-sm text-gold">{law.id}</p>
            <h2 className="font-serif text-3xl">{law.title}</h2>
            <p className="mt-3">{law.says}</p>
            {law.text ? (
              <p className="mt-3 text-dim">
                <Rich text={law.text} />
              </p>
            ) : null}
            <p className="mt-3">
              <span className="italic text-gold">In the app </span>
              {law.app}
            </p>
            <p className="mt-2">
              <span className="italic text-gold">Test </span>
              {law.test}
            </p>
          </li>
        ))}
      </ol>
    </Shell>
  );
}
