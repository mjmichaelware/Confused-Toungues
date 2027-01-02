// Only the pieces of the map that are on the screen, and one ring around them. Pieces that hold nothing are never asked for.

import { bytes } from "../data.js";

const ASKS = 6; // pieces asked for at once

/** maps: the record that says which pieces hold anything. arrived is called when a piece comes. */
export function shelf({ side, maps }, arrived) {
  const full = Object.fromEntries(Object.entries(maps).map(([name, map]) => [name, new Set(map.sheets.map(([level, x, y]) => `${level}/${x}.${y}`))]));
  const deepest = Math.max(...maps.original.sheets.map(([level]) => level)), held = new Map(), line = [];
  let out = 0;

  function next() {
    while (out < ASKS && line.length) {
      const { address, done } = line.shift();
      out += 1;
      bytes(`map/${address}`).then((body) => done({ n: body.byteLength / 8, at: new Uint16Array(body), kind: new Uint8Array(body), body }), () => { held.delete(address); done(null); })
        .finally(() => { out -= 1; next(); });
    }
  }

  /** A piece, now or later. Nothing at all where the map is empty. soon puts it before the ones that only might be needed. */
  function load(name, level, x, y, soon = true) {
    if (!full[name].has(`${level}/${x}.${y}`)) return null;
    const address = `${name}/${level}/${x}.${y}`;
    let one = held.get(address);
    if (!one) {
      one = { now: null, later: null };
      held.set(address, one);
      one.later = new Promise((done) => { line[soon ? "unshift" : "push"]({ address, done: (got) => { one.now = got; done(got); if (got) arrived(); } }); });
      next();
    }
    return one;
  }

  /** The pieces of one level under a window, in places of the deepest level: [{x, y, piece}]. ring asks for that many more on every side. */
  function under(name, level, window, ring = 0) {
    const wide = side * 2 ** level, out = [], last = Math.ceil(window.total / wide) - 1;
    for (let x = Math.max(0, Math.floor(window.x / wide) - ring); x <= Math.min(last, Math.floor((window.x + window.size) / wide) + ring); x += 1) {
      for (let y = Math.max(x, Math.floor(window.y / wide) - ring); y <= Math.min(last, Math.floor((window.y + window.size) / wide) + ring); y += 1) {
        const piece = load(name, level, x, y, !ring);
        if (piece) out.push({ x, y, piece });
      }
    }
    return out;
  }

  return {
    side, deepest, full, load, under,
    /** The finest level, from this one out, whose pieces under the window are all here. */
    ready(name, level, window) {
      for (let k = level; k <= deepest; k += 1) if (under(name, k, window).every((p) => p.piece.now)) return k;
      return deepest;
    },
  };
}

/** The strongest link under a dot. A dot of any level stands for a small square of pairs, and that square always lies inside one piece of the deepest level. */
export async function strongest(pieces, name, level, x, y) {
  const wide = 2 ** level, left = x * wide, top = y * wide, sx = Math.floor(left / pieces.side), sy = Math.floor(top / pieces.side);
  const got = await pieces.load(name, 0, sx, sy)?.later;
  let best = null;
  for (let i = 0; i < (got?.n ?? 0); i += 1) {
    const a = got.at[4 * i] + sx * pieces.side, b = got.at[4 * i + 1] + sy * pieces.side;
    if (a >= left && a < left + wide && b >= top && b < top + wide && (!best || got.kind[8 * i + 4] >= best.bits)) best = { a, b, bits: got.kind[8 * i + 4], language: got.kind[8 * i + 5], plane: got.kind[8 * i + 6], listed: got.kind[8 * i + 7] };
  }
  return best;
}

/** The strongest links whose dots stand in a window, as pairs: what the picture shows, for a table. */
export async function strongestIn(pieces, name, level, window, cut, most) {
  const wide = 2 ** level, found = [], out = new Map();
  for (const { x, y, piece } of pieces.under(name, level, window)) {
    const got = await piece.later;
    for (let i = 0; i < (got?.n ?? 0); i += 1) {
      const a = x * pieces.side + got.at[4 * i], b = y * pieces.side + got.at[4 * i + 1];
      if (got.kind[8 * i + 4] >= cut && (a + 1) * wide > window.x && (b + 1) * wide > window.y && a * wide < window.x + window.size && b * wide < window.y + window.size) found.push([got.kind[8 * i + 4], a, b]);
    }
  }
  for (const pair of await Promise.all(found.sort((a, b) => b[0] - a[0]).slice(0, most).map(([, a, b]) => strongest(pieces, name, level, a, b)))) if (pair) out.set(`${pair.a}-${pair.b}`, pair);
  return [...out.values()].sort((a, b) => b.bits - a.bits);
}
