// The first page is already in the HTML. This keeps a copy, so that coming back to it needs no request.

const first = location.search ? null : [...document.getElementById("page").children].map((x) => x.cloneNode(true));

export async function show() {
  if (first) return { title: "", body: first.map((x) => x.cloneNode(true)) };
  const text = await (await fetch("./")).text();
  return { title: "", body: [...new DOMParser().parseFromString(text, "text/html").getElementById("page").children] };
}
