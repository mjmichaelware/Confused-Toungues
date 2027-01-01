import { createFileRoute, Link } from "@tanstack/react-router";

export const Route = createFileRoute("/")({ component: Home });

const DOORS = [
  ["The land", "Where one verse meets another", "/land"],
  ["One word", "Uses, and what it was broken into", "/word"],
  ["Two verses", "A bridge, or none", "/bridge"],
  ["The answer desk", "The passage opens", "/desk"],
  ["The visions", "Ezekiel and Revelation, and nothing else", "/visions"],
  ["How we know", "Sources, chance, and what was not checked", "/know"],
] as const;

function Home() {
  return (
    <div className="min-h-dvh bg-ink text-paper">
      <main className="mx-auto max-w-3xl px-5 pt-10 pb-28">
        <p className="font-serif text-sm italic text-gold">A course, a desk, and a map</p>
        <h1 className="mt-2 font-serif text-5xl leading-none text-paper">
          Hebrew Book
          <span className="block">of Knowledge</span>
        </h1>
        <p className="hebrew mt-6 text-2xl text-paper" lang="he" dir="rtl">
          וַיַּבְדֵּל אֱלֹהִים בֵּין הָאוֹר וּבֵין הַחֹשֶׁךְ
        </p>
        <p className="mt-2 text-dim">And God divided the light from the darkness. Genesis 1:4</p>
        <form className="mt-8" action="/desk" method="get">
          <label className="block text-paper">
            What did they say the Bible says?
            <input
              name="q"
              className="mt-2 w-full border-0 border-b border-line bg-transparent py-3 font-serif text-xl text-paper outline-none"
            />
          </label>
        </form>
        <ol className="mt-8">
          {DOORS.map(([title, note, to]) => (
            <li key={to} className="border-t border-line">
              <Link to={to} className="block py-4">
                <span className="font-serif text-2xl text-paper">{title}</span>
                <span className="mt-1 block text-sm italic text-dim">{note}</span>
              </Link>
            </li>
          ))}
        </ol>
        <p className="mt-8 text-sm italic text-dim">
          code 1, data 0. No account. The links have not been measured again, so the map is not drawn.
        </p>
      </main>
    </div>
  );
}
