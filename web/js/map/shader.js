// The dots, drawn on the graphics chip where there is one and by hand where there is not. Both follow the same whole-number rules, so the picture is the same.

// Each language has one hue and runs from a dim ink to a bright one: Hebrew gold, Greek blue, and the two translations the color of the page.
const HUES = [[[74, 58, 34], [200, 162, 74], [255, 243, 212]], [[38, 58, 76], [91, 134, 168], [212, 232, 247]], [[66, 60, 50], [160, 148, 128], [239, 230, 214]], [[66, 60, 50], [160, 148, 128], [239, 230, 214]]];
const FLOOR = [12, 10, 9], EDGED = 6, INSIDE = 0.28; // a dot this wide shows its edge; a link that is on no public list is only an edge, with this much light inside

/** How high each number of bits stands, from 0 to 1. Counted by rank and not by bits, because every language has its own rare words: the same height means the same place from the top. */
export function heights({ real }) {
  const all = Math.log(real[0] + 1);
  return Float32Array.from({ length: 256 }, (_, bits) => (bits < real.length ? 1 - Math.log(real[bits] + 1) / all : 1));
}

/** The color of every number of bits in every language, as one strip of 256 for each. */
export function inks(map) {
  const high = heights(map), out = new Uint8Array(256 * 4 * 4);
  HUES.forEach((stops, language) => {
    for (let bits = 0; bits < 256; bits += 1) {
      const at = Math.min(1, 0.12 + 1.15 * high[bits]) * 2, k = Math.min(1, Math.floor(at));
      for (let c = 0; c < 3; c += 1) out[4 * (256 * language + bits) + c] = Math.round(stops[k][c] + (stops[k + 1][c] - stops[k][c]) * (at - k));
      out[4 * (256 * language + bits) + 3] = 255;
    }
  });
  return out;
}

const POINT = `attribute vec2 at; attribute vec4 kind; uniform vec2 corner, size; uniform float cell, dot, gap, cut; varying vec2 look, span; varying float open;
void main() { vec2 from = floor(corner + at * cell), p = from + dot * 0.5; span = floor(corner + (at + 1.0) * cell) - from - gap; gl_Position = vec4(p.x / size.x * 2.0 - 1.0, 1.0 - p.y / size.y * 2.0, kind.x < cut ? 2.0 : 0.0, 1.0); gl_PointSize = dot;
  look = vec2((kind.x + 0.5) / 256.0, (kind.y + 0.5) / 4.0); open = kind.w < 0.5 ? 1.0 : 0.0; }`;
const PAINT = `precision highp float; uniform sampler2D ink; uniform float dot, edge, alpha; varying vec2 look, span; varying float open;
void main() { vec2 p = floor(gl_PointCoord * dot), rest = floor(span + 0.5) - p; if (min(rest.x, rest.y) < 0.5) discard; bool inside = open > 0.5 && edge > 0.5 && min(p.x, p.y) >= edge && min(rest.x, rest.y) > edge + 0.5; gl_FragColor = vec4(texture2D(ink, look).rgb * alpha * (inside ? ${INSIDE} : 1.0), 1.0); }`;

/** A program from its two halves, and where each of its inputs is. Used by the land too. */
export function program(gl, ...halves) {
  const made = gl.createProgram();
  halves.forEach((text, i) => {
    const half = gl.createShader(i ? gl.FRAGMENT_SHADER : gl.VERTEX_SHADER);
    gl.shaderSource(half, text);
    gl.compileShader(half);
    gl.attachShader(made, half);
  });
  gl.linkProgram(made);
  if (!gl.getProgramParameter(made, gl.LINK_STATUS)) throw new Error("This chip does not know how to draw the map.");
  const to = (count, get, find) => Object.fromEntries(Array.from({ length: gl.getProgramParameter(made, count) }, (_, i) => gl[get](made, i).name).map((name) => [name, gl[find](made, name)]));
  return { made, ...to(gl.ACTIVE_ATTRIBUTES, "getActiveAttrib", "getAttribLocation"), ...to(gl.ACTIVE_UNIFORMS, "getActiveUniform", "getUniformLocation") };
}

function byChip(canvas, gl) {
  const p = program(gl, POINT, PAINT), stores = new WeakMap(), strips = new WeakMap();
  const widest = gl.getParameter(gl.ALIASED_POINT_SIZE_RANGE)[1];
  const store = (piece) => {
    if (!stores.has(piece)) { const at = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, at); gl.bufferData(gl.ARRAY_BUFFER, piece.body, gl.STATIC_DRAW); stores.set(piece, at); }
    return stores.get(piece);
  };
  const strip = (ink) => {
    if (!strips.has(ink)) {
      const at = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, at);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 256, 4, 0, gl.RGBA, gl.UNSIGNED_BYTE, ink);
      for (const [name, value] of [["MIN_FILTER", "NEAREST"], ["MAG_FILTER", "NEAREST"], ["WRAP_S", "CLAMP_TO_EDGE"], ["WRAP_T", "CLAMP_TO_EDGE"]]) gl.texParameteri(gl.TEXTURE_2D, gl[`TEXTURE_${name}`], gl[value]);
      strips.set(ink, at);
    }
    return strips.get(ink);
  };
  return { way: "chip", widest, draw(layers) {
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.clearColor(...FLOOR.map((c) => c / 255), 1);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE); // two languages at once are added up, each with its own share of the light
    gl.useProgram(p.made);
    gl.uniform2f(p.size, canvas.width, canvas.height);
    for (const { pieces, cell, dot, gap, edge, alpha, cut, ink } of layers) {
      gl.bindTexture(gl.TEXTURE_2D, strip(ink));
      for (const [name, value] of [["cell", cell], ["dot", dot], ["gap", gap], ["edge", edge], ["alpha", alpha], ["cut", cut]]) gl.uniform1f(p[name], value);
      for (const { piece, left, top } of pieces) {
        gl.bindBuffer(gl.ARRAY_BUFFER, store(piece));
        gl.enableVertexAttribArray(p.at);
        gl.enableVertexAttribArray(p.kind);
        gl.vertexAttribPointer(p.at, 2, gl.UNSIGNED_SHORT, false, 8, 0);
        gl.vertexAttribPointer(p.kind, 4, gl.UNSIGNED_BYTE, false, 8, 4);
        gl.uniform2f(p.corner, left, top);
        gl.drawArrays(gl.POINTS, 0, piece.n);
      }
    }
  } };
}

function byHand(canvas) {
  const pen = canvas.getContext("2d");
  return { way: "hand", widest: Infinity, draw(layers) {
    pen.globalCompositeOperation = "source-over";
    pen.fillStyle = `rgb(${FLOOR.join(" ")})`;
    pen.fillRect(0, 0, canvas.width, canvas.height);
    pen.globalCompositeOperation = "lighter";
    for (const { pieces, cell, gap, edge, alpha, cut, ink } of layers) {
      const color = (at, light) => `rgb(${[0, 1, 2].map((c) => Math.round(ink[at + c] * alpha * light)).join(" ")})`;
      for (const { piece, left, top } of pieces) {
        for (let i = 0; i < piece.n; i += 1) {
          const bits = piece.kind[8 * i + 4], x = Math.floor(left + piece.at[4 * i] * cell), y = Math.floor(top + piece.at[4 * i + 1] * cell);
          const w = Math.floor(left + (piece.at[4 * i] + 1) * cell) - x - gap, h = Math.floor(top + (piece.at[4 * i + 1] + 1) * cell) - y - gap; // as wide as its own place, so that lights side by side neither gap nor overlap
          if (bits < cut || x + w < 0 || y + h < 0 || x > canvas.width || y > canvas.height) continue;
          const at = 4 * (256 * piece.kind[8 * i + 5] + bits);
          if (!edge || piece.kind[8 * i + 7]) { pen.fillStyle = color(at, 1); pen.fillRect(x, y, w, h); continue; }
          pen.fillStyle = color(at, INSIDE);
          pen.fillRect(x + edge, y + edge, w - 2 * edge, h - 2 * edge);
          pen.fillStyle = color(at, 1);
          for (const r of [[0, 0, w, edge], [0, h - edge, w, edge], [0, edge, edge, h - 2 * edge], [w - edge, edge, edge, h - 2 * edge]]) pen.fillRect(x + r[0], y + r[1], r[2], r[3]);
        }
      }
    }
  } };
}

/** The best painter this phone has. hand asks for the plain one. */
export function painter(canvas, hand = false) {
  try {
    const gl = hand ? null : canvas.getContext("webgl", { alpha: false, antialias: false, depth: false, powerPreference: "low-power" });
    if (gl) return byChip(canvas, gl);
  } catch { /* an old chip: draw by hand, on a fresh canvas */ }
  if (!canvas.getContext("2d")) { const fresh = canvas.cloneNode(); canvas.replaceWith(fresh); return { ...byHand(fresh), canvas: fresh }; }
  return byHand(canvas);
}

/** The square a dot is cut from, the gap it leaves, and how wide its edge is, when a place is this many dots of the screen wide. */
export const shape = (cell) => ({ dot: Math.ceil(cell), gap: cell >= 8 ? 1 : 0, edge: cell >= EDGED ? Math.max(1, Math.floor(cell / 7)) : 0 });
