import { readFile } from "node:fs/promises";
import path from "node:path";

const SAFE = /^[a-z]+\.json$/;

export async function readBookFile(file: string): Promise<unknown> {
  if (!SAFE.test(file)) throw new Error("Unknown book file");
  const full = path.join(process.cwd(), "public", "book", file);
  return JSON.parse(await readFile(full, "utf8")) as unknown;
}
