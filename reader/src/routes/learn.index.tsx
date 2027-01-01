import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { PageTitle, SearchBox, Shell } from "@/components/shell";
import { load } from "@/lib/load";

type Lesson = { id: string; title: string; section: string };

const KEY = "hbok-clear";

export const Route = createFileRoute("/learn/")({
  loader: () => load<Lesson[]>("lessons.json"),
  component: Lessons,
});

function Lessons() {
  const lessons = Route.useLoaderData();
  const [q, setQ] = useState("");
  const [met, setMet] = useState<string[]>([]);
  const query = q.trim().toLowerCase();
  const shown = query
    ? lessons.filter((lesson) => `${lesson.id} ${lesson.title} ${lesson.section}`.toLowerCase().includes(query))
    : lessons;

  useEffect(() => {
    try {
      const raw = localStorage.getItem(KEY);
      const parsed = raw ? (JSON.parse(raw) as unknown) : [];
      if (Array.isArray(parsed)) setMet(parsed.filter((item) => typeof item === "string"));
    } catch {
      setMet([]);
    }
  }, []);

  let section = "";
  return (
    <Shell>
      <PageTitle
        kicker="Hebrew from nothing"
        title="Lessons"
        lede="One sitting each. You move on when you can say the difference in your own words. Nothing here is a grade."
      />
      <SearchBox value={q} onChange={setQ} label="Find a lesson" />
      <ol>
        {shown.map((lesson) => {
          const head = lesson.section !== section;
          section = lesson.section;
          return (
            <li key={lesson.id}>
              {head && !query ? <h2 className="mt-8 mb-2 font-serif text-sm italic text-gold">{lesson.section}</h2> : null}
              <Link to="/learn/$id" params={{ id: lesson.id }} className="block border-t border-line py-4">
                <p className="text-sm text-dim">
                  {lesson.id}
                  {met.includes(lesson.id) ? <span className="italic text-gold"> · met</span> : null}
                </p>
                <p className="font-serif text-2xl text-paper">{lesson.title}</p>
              </Link>
            </li>
          );
        })}
      </ol>
      {shown.length === 0 ? <p className="text-dim">No lesson by that name.</p> : null}
    </Shell>
  );
}