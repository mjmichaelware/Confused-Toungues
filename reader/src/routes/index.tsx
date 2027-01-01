import { createFileRoute, Link } from "@tanstack/react-router";

export const Route = createFileRoute("/")({ component: Home });

const CONTENTS = [
  ["Lessons", "Fifty-five, from the first letter", "/learn"],
  ["Contrasts", "One hundred and four pairs", "/contrasts"],
  ["Hundred verses", "Easiest first", "/graded"],
  ["Answer desk", "Three hundred and fifty-five claims", "/desk"],
  ["Words", "The eight hundred commonest", "/word"],
  ["Chapters", "Nine hundred and twenty-nine", "/read"],
  ["The land", "Sixteen hundred strongest links", "/land"],
  ["Two verses", "Thirty bridges written out", "/bridge"],
  ["Visions", "Ezekiel and Revelation", "/visions"],
  ["Laws", "Twenty-six, each with a test", "/laws"],
  ["How we know", "What was not checked", "/know"],
  ["Every atom", "Three hundred and fourteen", "/atoms"],
] as const;

function Home() {
  return (
    <div className="min-h-dvh bg-ink text-paper">
      <section className="relative">
        <img
          src="/figures/square.png"
          alt="The square of verse pairs. Gold marks pairs of thirty bits or more. The rest is dark."
          className="h-[52dvh] w-full object-cover object-center"
        />
        <p className="absolute inset-x-0 bottom-0 bg-ink/80 px-5 py-3 text-center font-serif text-sm italic text-paper">
          Every pair of verses has a place. Gold is thirty bits or more.
        </p>
      </section>
      <section className="mx-auto max-w-3xl px-5 pt-8 pb-28">
        <p className="font-serif text-sm italic text-gold">A course, a desk, and a map</p>
        <h1 className="mt-2 font-serif text-5xl leading-none text-paper">
          Hebrew Book
          <span className="block">of Knowledge</span>
        </h1>
        <p className="hebrew mt-6 text-2xl text-paper" lang="he" dir="rtl">
          וַיַּבְדֵּל אֱלֹהִים בֵּין הָאוֹר וּבֵין הַחֹשֶׁךְ
        </p>
        <p className="mt-2 text-dim">And God divided the light from the darkness. Genesis 1:4</p>
        <dl className="mt-8 grid grid-cols-2 gap-x-6 gap-y-5 border-t border-line pt-6">
          {(
            [
              ["461,339", "words"],
              ["55", "lessons"],
              ["355", "answers"],
              ["314", "build atoms"],
              ["1,729", "word and chapter pages"],
            ] as const
          ).map(([n, label], index) => (
            <div key={label} className={index === 4 ? "col-span-2" : undefined}>
              <dt className="font-serif text-3xl text-gold">{n}</dt>
              <dd className="text-sm text-dim">{label}</dd>
            </div>
          ))}
        </dl>
        <nav className="mt-10" aria-label="Contents">
          <ol>
            {CONTENTS.map(([title, note, to]) => (
              <li key={to} className="border-t border-line">
                <Link to={to} className="flex min-h-14 items-baseline justify-between gap-4 py-3">
                  <span className="font-serif text-2xl text-paper">{title}</span>
                  <span className="text-right text-sm italic text-dim">{note}</span>
                </Link>
              </li>
            ))}
          </ol>
        </nav>
      </section>
    </div>
  );
}
