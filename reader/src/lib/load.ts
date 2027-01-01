import { createServerFn } from "@tanstack/react-start";

const readBook = createServerFn({ method: "POST", strict: false })
  .validator((file: string) => {
    if (!/^[a-z]+\.json$/.test(file)) throw new Error("Unknown book file");
    return file;
  })
  .handler(async ({ data }) => {
    const { readBookFile } = await import("./book.server");
    return readBookFile(data);
  });

const cache = new Map<string, Promise<unknown>>();

export function load<T>(file: string): Promise<T> {
  let pending = cache.get(file);
  if (!pending) {
    pending = readBook({ data: file }).catch((error: unknown) => {
      cache.delete(file);
      throw error;
    });
    cache.set(file, pending);
  }
  return pending as Promise<T>;
}

export function slug(value: string): string {
  return value
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}
