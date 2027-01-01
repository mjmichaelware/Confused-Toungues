import { createFileRoute, Link } from "@tanstack/react-router";
import { useState } from "react";
import { Rich } from "@/components/rich";
import { PageTitle, Shell } from "@/components/shell";
import { load, slug } from "@/lib/load";

type Book = { name: string; easiest: string };
type Chapter = {
  id: string;
  book: string;
  size: string;
  order: string;
  verbs: string;
  own: string;
  only: string;
  learn: string;
  reaches: string;
  start: string;
};

export const Route = createFileRoute("/read/$slug")({
  loader: async ({ params }) => {
    const [books, chapters] = await Promise.all([load<Book[]>("books.json"), load<Chapter[]>("chapters.json")]);
    const book = books.find((item) => slug(item.name) === params.slug);
    if (!book) throw new Error("No such book");
    return { book, chapters: chapters.filter((chapter) => chapter.book === book.name) };
  },
  component: BookPage,
});

function BookPage() {
  const { book, chapters } = Route.useLoaderData();
  const [open, setOpen] = useState<string | null>(chapters[0]?.id ?? null);
  return (
    <Shell>
      <Link to="/read" className="mb-6 inline-block text-sm italic text-gold">
        All books
      </Link>
      <PageTitle kicker="Reading order inside the book" title={book.name} lede={book.easiest ? `Easiest first: ${book.easiest}` : undefined} />
      <ol>
        {chapters.map((chapter) => {
          const on = open === chapter.id;
          return (
            <li key={chapter.id} className="border-t border-line">
              <button type="button" className="w-full py-4 text-left" onClick={() => setOpen(on ? null : chapter.id)}>
                <span className="font-serif text-2xl">{chapter.id}</span>
                <span className="mt-1 block text-sm text-dim">{chapter.size}</span>
              </button>
              {on ? (
                <div className="space-y-3 pb-5 text-dim">
                  <p>{chapter.order}</p>
                  <p>{chapter.verbs}</p>
                  {chapter.own ? (
                    <p>
                      <Rich text={chapter.own} />
                    </p>
                  ) : null}
                  {chapter.only ? (
                    <p>
                      <Rich text={chapter.only} />
                    </p>
                  ) : null}
                  {chapter.learn ? <p>Learn first {chapter.learn}</p> : null}
                  {chapter.reaches ? (
                    <p>
                      <Rich text={chapter.reaches} />
                    </p>
                  ) : null}
                  {chapter.start ? (
                    <p className="text-paper">
                      <Rich text={chapter.start} />
                    </p>
                  ) : null}
                </div>
              ) : null}
            </li>
          );
        })}
      </ol>
    </Shell>
  );
}
