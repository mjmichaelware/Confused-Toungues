// Runs before the page is drawn, so that a person who reads on paper color never sees a dark flash.
try {
  const held = JSON.parse(localStorage.getItem("page")) ?? {};
  Object.assign(document.documentElement.dataset, { light: held.light ?? "dark", size: held.size ?? "2" });
} catch { /* nothing kept yet */ }
