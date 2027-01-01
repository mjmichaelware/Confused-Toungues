import { createFileRoute, Link } from "@tanstack/react-router";
import { PageTitle, Shell } from "@/components/shell";

export const Route = createFileRoute("/more")({ component: More });

const LINKS = [
  ["/read", "Chapters", "What to know before each of 929"],
  ["/contrasts", "Contrasts", "104 pairs, the mark covered until you look"],
  ["/graded", "Hundred verses", "From the easy end"],
  ["/bridge", "Two verses", "The 30 bridges written in the book"],
  ["/visions", "Visions", "Ezekiel beside Revelation"],
  ["/laws", "Laws", "26 rules, each with a test"],
  ["/know", "How we know", "Sources, hashes, what was not checked"],
  ["/atoms", "Every atom", "314 build steps, in the book’s order"],
] as const;

function More() {
  return (
    <Shell>
      <PageTitle kicker="Also in the book" title="More" lede="The same words, opened from the side." />
      <ul>
        {LINKS.map(([to, title, note]) => (
          <li key={to} className="border-t border-line">
            <Link to={to} className="block py-4">
              <span className="font-serif text-2xl">{title}</span>
              <span className="mt-1 block text-sm italic text-dim">{note}</span>
            </Link>
          </li>
        ))}
      </ul>
    </Shell>
  );
}
