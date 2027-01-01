import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { Rich } from "@/components/rich";
import { PageTitle, Shell, Neighbors, type Step } from "@/components/shell";
import { load } from "@/lib/load";

type Field = { key: string; value: string };
type Lesson = {
  id: string;
  title: string;
  section: string;
  needs: string;
  contrast: string;
  done: string;
  fields: Field[];
};

const KEY = "hbok-clear";

export const Route = createFileRoute("/learn/$id")({
  loader: async ({ params }) => {
    const lessons = await load<Lesson[]>("lessons.json");
    const index = lessons.findIndex((item) => item.id === params.id);
    if (index < 0) throw new Error(`No lesson ${params.id}`);
    const step = (item?: Lesson): Step | null => (item ? { id: item.id, title: item.title } : null);
    return { lesson: lessons[index], prev: step(lessons[index - 1]), next: step(lessons[index + 1]) };
  },
  component: LessonPage,
});

function readClear(): string[] {
  try {
    const raw = localStorage.getItem(KEY);
    const parsed = raw ? (JSON.parse(raw) as unknown) : [];
    return Array.isArray(parsed) ? parsed.filter((item) => typeof item === "string") : [];
  } catch {
    return [];
  }
}

function LessonPage() {
  const { lesson, prev, next } = Route.useLoaderData();
  const [clear, setClear] = useState(false);

  useEffect(() => {
    setClear(readClear().includes(lesson.id));
  }, [lesson.id]);

  function mark(next: boolean) {
    const ids = new Set(readClear());
    if (next) ids.add(lesson.id);
    else ids.delete(lesson.id);
    localStorage.setItem(KEY, JSON.stringify([...ids]));
    setClear(next);
  }

  return (
    <Shell>
      <Link to="/learn" className="mb-6 inline-block text-sm italic text-gold">
        All lessons
      </Link>
      <PageTitle kicker={`${lesson.id} · ${lesson.section}`} title={lesson.title} />
      {lesson.needs ? (
        <p className="mb-6 text-dim">
          Needs <span className="text-paper">{lesson.needs}</span>
        </p>
      ) : null}
      <div className="space-y-6">
        {lesson.fields.map((field, index) =>
          field.key === "ROW" ? (
            <p key={index} className="border-b border-line py-2 text-base">
              <Rich text={field.value.replace(/^\|/, "").replace(/\|/g, "  ·  ")} />
            </p>
          ) : field.key === "CONTRAST" ? (
            <aside key={index} className="border-l-2 border-gold pl-4">
              <p className="text-sm italic text-gold">Contrast</p>
              <p className="mt-2">
                <Rich text={field.value} />
              </p>
            </aside>
          ) : field.key === "DONE WHEN" ? (
            <p key={index} className="text-dim">
              <span className="italic text-gold">Done when </span>
              <Rich text={field.value} />
            </p>
          ) : (
            <p key={index}>
              <span className="italic text-dim">{field.key.toLowerCase()} </span>
              <Rich text={field.value} />
            </p>
          ),
        )}
      </div>
      <div className="mt-10 flex gap-3">
        <button
          type="button"
          onClick={() => mark(true)}
          className={`min-h-12 flex-1 border px-4 font-serif text-lg ${clear ? "border-gold text-gold" : "border-line text-paper"}`}
        >
          Clear
        </button>
        <button
          type="button"
          onClick={() => mark(false)}
          className="min-h-12 flex-1 border border-line px-4 font-serif text-lg text-paper"
        >
          Show me again
        </button>
      </div>
      <p className="mt-3 text-sm text-dim">Your word decides when it comes back. There is no grade.</p>
      <Neighbors kind="learn" prev={prev} next={next} />
    </Shell>
  );
}
