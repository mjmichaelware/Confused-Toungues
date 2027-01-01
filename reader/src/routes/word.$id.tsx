import { createFileRoute, Link } from "@tanstack/react-router";
import { Rich } from "@/components/rich";
import { PageTitle, Shell, Neighbors, type Step } from "@/components/shell";
import { load } from "@/lib/load";

type Word = {
  id: string;
  title: string;
  entry: string;
  where: string;
  written: string;
  english: string;
  kjv: string;
  greek: string;
  same: string;
  like: string;
  company: string;
  read: string;
  sound: string;
  verse: string;
  needs: string;
};

const ORDER: Array<[keyof Word, string]> = [
  ["entry", "Entry"],
  ["where", "Where"],
  ["written", "Written"],
  ["english", "English share"],
  ["kjv", "King James"],
  ["greek", "Greek"],
  ["same", "Same letters"],
  ["like", "Looks like"],
  ["company", "Keeps company with"],
  ["read", "Read"],
  ["sound", "Sound"],
  ["verse", "King James, the line"],
  ["needs", "Needs"],
];

export const Route = createFileRoute("/word/$id")({
  loader: async ({ params }) => {
    const words = await load<Word[]>("words.json");
    const index = words.findIndex((item) => item.id === params.id);
    if (index < 0) throw new Error(`No word ${params.id}`);
    const step = (item?: Word): Step | null => (item ? { id: item.id, title: item.title } : null);
    return { word: words[index], prev: step(words[index - 1]), next: step(words[index + 1]) };
  },
  component: WordPage,
});

function WordPage() {
  const { word, prev, next } = Route.useLoaderData();
  return (
    <Shell>
      <Link to="/word" className="mb-6 inline-block text-sm italic text-gold">
        All words
      </Link>
      <PageTitle kicker={word.id} title={word.title} />
      {ORDER.map(([key, label]) => {
        const value = word[key];
        if (!value || key === "title" || key === "id") return null;
        const greek = key === "greek";
        return (
          <section key={key} className="border-t border-line py-4">
            <h2 className="text-sm italic text-gold">{label}</h2>
            <p className={`mt-2 ${greek ? "text-greek" : ""}`}>
              <Rich text={String(value)} />
            </p>
          </section>
        );
      })}
      <Neighbors kind="word" prev={prev} next={next} />
    </Shell>
  );
}
