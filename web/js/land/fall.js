// What a translation loses, made visible: a link that stood among the strongest and is nowhere on the new map leaves a ring on the ground where it stood. A ring opens the words that came apart.

const CLOSE = 18, MOST = 14; // a ring may not come nearer to another than this many points

/** The lost links inside the window, the strongest first and never two on top of each other. Each ring is as light as the translation is present. */
export function rings(told, blend, window, long) {
  const out = [], by = long / window.size;
  for (const [name, light] of blend) {
    const mine = [];
    for (const [x, y, bits] of told.maps[name].sunk) {
      const inside = x >= window.x && y >= window.y && x < window.x + window.size && y < window.y + window.size;
      if (inside && mine.every((r) => Math.hypot(r.x - x, r.y - y) * by > CLOSE)) mine.push({ x, y, bits, light });
      if (mine.length === MOST) break;
    }
    out.push(...mine);
  }
  return out;
}

/** The ring a finger touched, if it touched one. places gives each ring's place on the picture. */
export function touched(found, place, px, py, reach) {
  return found.filter((r) => r.light > 0.5).map((r) => { const [x, y] = place(r); return [Math.hypot(x - px, y - py), r]; }).filter(([far]) => far < reach).sort((a, b) => a[0] - b[0])[0]?.[1] ?? null;
}

/** Draw a ring that lies on the ground: round on the flat map, leaning with the land. around gives a point of the picture for each step of the circle. */
export function drop(pen, ring, color, around) {
  pen.globalAlpha = ring.light;
  pen.strokeStyle = color;
  pen.lineWidth = 2;
  pen.beginPath();
  for (let k = 0; k <= 24; k += 1) pen[k ? "lineTo" : "moveTo"](...around((k / 12) * Math.PI));
  pen.stroke();
  pen.globalAlpha = 1;
}
