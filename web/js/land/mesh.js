// The lights of the map, lifted. The height of a place is how far up the list of its own language its strongest link stands, counted from the line where luck stops.

const MOST = 250; // points along one side: 62,500 in all, as many as an old chip can count
const WHOLE = 65535, SLOPES = [[0, 0, 1], [1, 0, 0.55], [0, 1, 0.55], [1, 1, 0.34], [2, 0, 0.16], [0, 2, 0.16]];

/** The number of bits from which at most one link in a hundred is luck's. Weaker links lie on the floor. */
export function floor({ real, luck }) {
  const at = real.findIndex((n, bits) => luck[bits] <= n / 100);
  return at < 0 ? real.length : at;
}

/** How high each number of bits stands above the floor: the strongest link of a language is 1. heights is the list the colors use. */
export function lifts(map, heights) {
  const low = heights[floor(map)] ?? 1, top = heights[map.real.findLastIndex((n) => n > 0)];
  return heights.map((high) => Math.min(1, Math.max(0, (high - low) / (top - low))) ** 0.8);
}

/** The level of the map whose dots fit this many points, and the grid that covers the window. */
export function grid(window) {
  const level = Math.max(0, Math.ceil(Math.log2(window.size / (MOST - 4)))), wide = 2 ** level;
  const x = Math.max(0, Math.floor(window.x / wide)), y = Math.max(0, Math.floor(window.y / wide));
  const side = Math.min(MOST, Math.ceil(window.size / wide) + 2);
  return { level, wide, x, y, side, key: `${level}/${x}.${y}/${side}` };
}

/** Heights of one language over the grid, four numbers a point: its own, the one to its right, the one below, and how Greek it is. A lone peak gets slopes, so that it is a hill and no needle. */
export function field(g, pieces, lift, side) {
  const high = new Float32Array(g.side * g.side), blue = new Float32Array(g.side * g.side), out = new Uint16Array(4 * g.side * g.side);
  for (const { x, y, piece } of pieces) {
    for (let i = 0; i < piece.now.n; i += 1) {
      const up = lift[piece.now.kind[8 * i + 4]], a = x * side + piece.now.at[4 * i] - g.x, b = y * side + piece.now.at[4 * i + 1] - g.y;
      if (!up || a < -2 || b < -2 || a > g.side + 1 || b > g.side + 1) continue;
      for (const [dx, dy, part] of SLOPES) {
        for (const [p, q] of new Set([[a + dx, b + dy], [a - dx, b + dy], [a + dx, b - dy], [a - dx, b - dy]])) {
          const k = q * g.side + p;
          if (p < 0 || q < 0 || p >= g.side || q >= g.side || high[k] >= up * part) continue;
          high[k] = up * part;
          blue[k] = piece.now.kind[8 * i + 5] === 1 ? 1 : 0;
        }
      }
    }
  }
  for (let q = 0, k = 0; q < g.side; q += 1) {
    for (let p = 0; p < g.side; p += 1, k += 1) {
      out[4 * k] = Math.min(1, high[k]) * WHOLE;
      out[4 * k + 1] = (p + 1 < g.side ? high[k + 1] : high[k]) * WHOLE;
      out[4 * k + 2] = (q + 1 < g.side ? high[k + g.side] : high[k]) * WHOLE;
      out[4 * k + 3] = blue[k] * WHOLE;
    }
  }
  return out;
}

/** The points and the triangles of a grid. Only the half where the second verse is the later one is land; past it there is nothing to draw. */
export function ground(g) {
  const at = new Uint16Array(2 * g.side * g.side), order = [];
  for (let q = 0, k = 0; q < g.side; q += 1) {
    for (let p = 0; p < g.side; p += 1, k += 1) {
      at[2 * k] = (p / (g.side - 1)) * WHOLE;
      at[2 * k + 1] = (q / (g.side - 1)) * WHOLE;
      if (p + 1 < g.side && q + 1 < g.side && g.y + q + 1 >= g.x + p) {
        order.push(k, k + g.side, k + g.side + 1);
        if (g.y + q >= g.x + p) order.push(k, k + g.side + 1, k + 1);
      }
    }
  }
  return { at, order: Uint16Array.from(order) };
}
