// Some people get sick from things that move. Where the phone says so, everything arrives at once, and nothing ever moves by itself.

export const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Call step with 0 to 1 over this many thousandths of a second, slower at both ends. Returns a way to stop it. */
export function glide(long, step) {
  if (still()) { step(1); return () => null; }
  let frame = 0, start = null;
  const next = (now) => {
    start ??= now;
    const t = Math.min(1, (now - start) / long);
    step(t < 0.5 ? 2 * t * t : 1 - 2 * (1 - t) ** 2);
    if (t < 1) frame = requestAnimationFrame(next);
  };
  frame = requestAnimationFrame(next);
  return () => cancelAnimationFrame(frame);
}
