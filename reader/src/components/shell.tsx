import { Link, useRouterState } from "@tanstack/react-router";
import type { ReactNode } from "react";
import { Rich } from "@/components/rich";

const TABS = [
  { to: "/learn", label: "Lessons" },
  { to: "/desk", label: "Desk" },
  { to: "/word", label: "Words" },
  { to: "/land", label: "Land" },
  { to: "/more", label: "More" },
] as const;

export function Shell({ children, wide = false }: { children: ReactNode; wide?: boolean }) {
  const path = useRouterState({ select: (s) => s.location.pathname });
  return (
    <div className="min-h-dvh bg-ink text-paper">
      <header className="sticky top-0 z-20 border-b border-line bg-ink/95 px-5 py-3 backdrop-blur">
        <div className="mx-auto flex max-w-3xl items-baseline justify-between">
          <Link to="/" className="font-serif text-xl text-paper">
            Hebrew Book
          </Link>
          <span className="font-serif text-sm italic text-dim">of Knowledge</span>
        </div>
      </header>
      <main className={`mx-auto w-full px-5 pt-6 pb-28 ${wide ? "max-w-5xl" : "max-w-3xl"}`}>
        {children}
      </main>
      <nav className="fixed inset-x-0 bottom-0 z-20 border-t border-line bg-ink/95 backdrop-blur" aria-label="Sections">
        <ul className="mx-auto flex max-w-3xl">
          {TABS.map((tab) => {
            const on = path === tab.to || path.startsWith(`${tab.to}/`);
            return (
              <li key={tab.to} className="flex-1">
                <Link
                  to={tab.to}
                  className={`flex h-14 items-center justify-center font-serif text-base ${on ? "text-gold" : "text-dim"}`}
                >
                  {tab.label}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>
    </div>
  );
}

export function PageTitle({ kicker, title, lede }: { kicker?: string; title: string; lede?: string }) {
  return (
    <header className="mb-8">
      {kicker ? <p className="mb-2 font-serif text-sm italic text-gold">{kicker}</p> : null}
      <h1 className="font-serif text-4xl leading-tight text-paper">
        <Rich text={title} />
      </h1>
      {lede ? <p className="mt-3 max-w-xl text-dim">{lede}</p> : null}
    </header>
  );
}

export function SearchBox({
  value,
  onChange,
  label,
}: {
  value: string;
  onChange: (value: string) => void;
  label: string;
}) {
  return (
    <label className="mb-6 block">
      <span className="sr-only">{label}</span>
      <input
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={label}
        className="w-full border-b border-line bg-transparent py-3 font-serif text-xl text-paper outline-none placeholder:text-dim"
      />
    </label>
  );
}

export type Step = { id: string; title: string };

export function Neighbors({
  kind,
  prev,
  next,
}: {
  kind: "learn" | "word" | "desk";
  prev: Step | null;
  next: Step | null;
}) {
  if (!prev && !next) return null;
  return (
    <nav className="mt-12 grid grid-cols-2 gap-3 border-t border-line pt-6" aria-label="Nearby">
      {prev ? <StepLink kind={kind} step={prev} label="Before" align="left" /> : <span />}
      {next ? <StepLink kind={kind} step={next} label="Next" align="right" /> : null}
    </nav>
  );
}

function StepLink({
  kind,
  step,
  label,
  align,
}: {
  kind: "learn" | "word" | "desk";
  step: Step;
  label: string;
  align: "left" | "right";
}) {
  const className = `flex min-h-16 flex-col justify-center border border-line px-3 py-3 ${align === "right" ? "text-right" : ""}`;
  const body = (
    <>
      <span className="text-sm italic text-dim">{label}</span>
      <span className="mt-1 line-clamp-2 font-serif text-lg leading-snug text-paper">
        <Rich text={step.title} />
      </span>
    </>
  );
  if (kind === "learn") {
    return (
      <Link to="/learn/$id" params={{ id: step.id }} className={className}>
        {body}
      </Link>
    );
  }
  if (kind === "word") {
    return (
      <Link to="/word/$id" params={{ id: step.id }} className={className}>
        {body}
      </Link>
    );
  }
  return (
    <Link to="/desk/$id" params={{ id: step.id }} className={className}>
      {body}
    </Link>
  );
}