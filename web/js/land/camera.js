// Where you stand when the map is a land. You can lean and turn, but never go under it, upside down, or so far round that the books change sides.

import { glide } from "../motion.js";

const HOME = { turn: 0.3, tilt: 0.68 }; // turned a little, looking down at about forty degrees, with the near side of the land closest to you
const LIMITS = { turn: [-1.25, 1.25], tilt: [0.35, 1.5] };
const OPEN = 0.62, BACK = 2.35; // how wide the eye is, and how far back it stands
export const TALL = 0.17; // the highest peak, when the side of the land is 1

/** What the eye sees: a matrix for the chip, and the same sum by hand for names, rings and fingers. */
export function camera(changed) {
  const at = { ...HOME, x: 0.5, y: 0.5 };
  let stop = () => null;
  const hold = (name, value) => { at[name] = Math.min(LIMITS[name][1], Math.max(LIMITS[name][0], value)); };

  /** Turn about the upright, lean, step back, and make far things small. Written out, column by column. */
  function matrix() {
    const s = Math.sin(at.turn), c = Math.cos(at.turn), u = Math.sin(at.tilt), v = Math.cos(at.tilt), f = 1 / Math.tan(OPEN / 2), near = 0.05, far = 6;
    const z = (far + near) / (near - far), w = (2 * far * near) / (near - far);
    // world: x to the right, y up, z toward you. seen: x' = xc + zs, y' = yv - u(zc - xs), z' = yu + v(zc - xs) - back, and the chip wants y up
    const row = { x: [c, 0, s, 0], y: [u * s, v, -u * c, 0], z: [-v * s, u, v * c, -BACK] };
    return Float32Array.from([0, 1, 2, 3].flatMap((k) => [f * row.x[k], f * row.y[k], z * row.z[k] + (k === 3 ? w : 0), -row.z[k]]));
  }

  /** A place on the land (0 to 1 each way, height 0 to 1) as a place on a picture this many points wide. */
  function seen(m, x, y, high, long) {
    const p = [x - at.x, high * TALL, y - at.y, 1], out = [0, 1, 3].map((r) => p.reduce((sum, v, k) => sum + v * m[4 * k + r], 0));
    return [(out[0] / out[2] * 0.5 + 0.5) * long, (0.5 - out[1] / out[2] * 0.5) * long, out[2]];
  }

  return {
    at, matrix, seen,
    /** Stand before the middle of what there is to see: empty is the share of the picture that lies past the line where a verse meets itself. */
    face(empty) { at.x = 0.5 - 0.04 * empty; at.y = 0.5 + 0.27 * empty; },
    drag(x, y) { stop(); hold("turn", at.turn + x * 0.006); hold("tilt", at.tilt + y * 0.005); changed(); },
    /** One double tap, or Escape, from anywhere. */
    home() {
      const from = { ...at };
      stop();
      stop = glide(450, (t) => { for (const name of Object.keys(HOME)) at[name] = from[name] + (HOME[name] - from[name]) * t; changed(); });
    },
  };
}
