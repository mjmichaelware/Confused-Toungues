// The person's own part: read with mine(), changed with tell(). It stays on the device the book runs on.

async function read(came) {
  const body = await came.json().catch(() => null);
  if (!came.ok) throw new Error(body?.problem ?? "Your own pages work where the book itself is running, such as on your phone.");
  return body;
}

export const mine = async (name, asked = {}) => read(await fetch(`mine/${name}?${new URLSearchParams(asked)}`, { cache: "no-store" }));
export const tell = async (name, sent = {}) => read(await fetch(`mine/${name}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(sent) }));

/** "2027-01-09" -> "Saturday, January 9" */
export const shown = (day) => new Date(`${day}T12:00`).toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric" });
