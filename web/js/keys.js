// Every picture can be used without a mouse or a finger. The arrows, Enter and Escape mean the same on all of them, and Tab always leads out.

/** table: {ArrowLeft: act, "+": act, ...}. Only the picture itself listens, never a box or a button inside it. */
export function keys(at, table) {
  at.tabIndex = 0;
  at.addEventListener("keydown", (event) => {
    if (event.target !== at || event.ctrlKey || event.metaKey || event.altKey || !table[event.key]) return;
    event.preventDefault();
    table[event.key](event.shiftKey);
  });
  return at;
}
