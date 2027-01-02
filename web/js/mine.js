// The person's own part: read with mine(), changed with tell(). It stays on the device the book runs on.

async function read(came) {
  const body = await came.json().catch(() => null);
  if (!came.ok) throw new Error(body?.problem ?? "Your own pages work where the book itself is running, such as on your phone.");
  return body;
}

export const mine = async (name, asked = {}) => read(await fetch(`mine/${name}?${new URLSearchParams(asked)}`, { cache: "no-store" }));
export const tell = async (name, sent = {}) => read(await fetch(`mine/${name}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(sent) }));

/** A change that answers in steps. each is called with every step as it comes. */
export async function told(name, sent, each) {
  const came = await fetch(`mine/${name}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(sent) });
  if (!came.ok) await read(came);
  const from = came.body.pipeThrough(new TextDecoderStream()).getReader();
  for (let held = "", piece = await from.read(); !piece.done; piece = await from.read()) {
    const lines = (held + piece.value).split("\n");
    held = lines.pop();
    lines.filter(Boolean).forEach((line) => each(JSON.parse(line)));
  }
}

/** A file that goes to the book on this phone: a photo of a page, or a copy of your part. */
export const give = async (name, file, type) => read(await fetch(`mine/${name}`, { method: "POST", headers: { "Content-Type": type }, body: file }));

/** "2027-01-09" -> "Saturday, January 9" */
export const shown = (day) => new Date(`${day}T12:00`).toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric" });
