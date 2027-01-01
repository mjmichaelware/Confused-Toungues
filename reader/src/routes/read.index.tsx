import { createFileRoute, Link } from "@tanstack/react-router";
import { PageTitle, Shell } from "@/components/shell";
import { load, slug } from "@/lib/load";

type Book = { name: string; easiest: string };

export const Route = createFileRoute("/read/")({
  loader: () => load<Book[]>("books.json"),
  component: Books,
});

function Books() {
  const books = Route.useLoaderData();
  return (
    <Shell>
      <PageTitle
        kicker="Chapter pages"
        title="Before you read"
        lede="Nine hundred and twenty-nine chapters. Each line is what the book counted: size, its own words, and one verse to start with. The chapters themselves are not pasted here a second time."
      />
      <ol>
        {books.map((book, index) => (
          <li key={book.name} className="border-t border-line">
            <Link to="/read/$slug" params={{ slug: slug(book.name) }} className="flex min-h-14 items-baseline justify-between py-3">
              <span className="font-serif text-2xl">{book.name}</span>
              <span className="text-sm text-dim">{index + 1}</span>
            </Link>
          </li>
        ))}
      </ol>
    </Shell>
  );
}
