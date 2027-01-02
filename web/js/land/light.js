// One low sun in the east, like a lamp beside a page. No shine and no glow: paper takes light softly and gives none back.

import { program } from "../map/shader.js";
import { TALL } from "./camera.js";

// The floor is the color of the page. Land climbs from a dark warm brown to paper; Greek land leans to its own blue.
const LIFT = `attribute vec2 at; attribute vec4 one; attribute vec4 two; uniform mat4 eye; uniform vec2 middle; uniform float mixed, step; varying float high, blue; varying vec3 up;
void main() { vec4 h = mix(one, two, mixed); high = h.x; blue = h.w; up = normalize(vec3((h.x - h.y) * ${TALL}, step, (h.x - h.z) * ${TALL}));
  gl_Position = eye * vec4(at.x - middle.x, h.x * ${TALL}, at.y - middle.y, 1.0); }`;
const SHADE = `precision mediump float; varying float high, blue; varying vec3 up;
const vec3 SUN = vec3(0.83, 0.5, 0.25);
float grain(vec2 p) { return fract(sin(dot(p, vec2(12.99, 78.23))) * 437.58); }
void main() {
  float lit = max(0.0, dot(normalize(up), SUN)), soft = 0.42 + 0.68 * smoothstep(0.0, 0.9, lit);
  float far = sqrt(high);
  vec3 land = mix(mix(vec3(0.42, 0.32, 0.18), vec3(0.98, 0.88, 0.66), far), mix(vec3(0.2, 0.3, 0.4), vec3(0.76, 0.89, 0.98), far), blue);
  float edge = smoothstep(0.62, 0.95, up.x) * 0.22; // the side that faces the sun is warmer
  vec3 floor_ = vec3(0.135, 0.12, 0.098);
  vec3 color = mix(floor_, land * soft + vec3(edge, edge * 0.7, edge * 0.35), smoothstep(0.0, 0.1, high));
  gl_FragColor = vec4(min(color * (0.97 + 0.06 * grain(floor(gl_FragCoord.xy))), 0.96), 1.0); // paper is never white
}`;
const GROUND = [0x12 / 255, 0x10 / 255, 0x0e / 255];

/** Draws a mesh from mesh.js. Returns null where the phone has no graphics chip to ask. */
export function lamp(canvas) {
  let gl = null;
  try { gl = canvas.getContext("webgl", { alpha: false, antialias: true, powerPreference: "low-power" }); } catch { /* no land on this phone */ }
  if (!gl) return null;
  const p = program(gl, LIFT, SHADE), stores = Object.fromEntries(["at", "one", "two", "order"].map((name) => [name, gl.createBuffer()]));
  const held = {};
  const fill = (name, body, kind = gl.ARRAY_BUFFER) => { if (held[name] !== body) { gl.bindBuffer(kind, stores[name]); gl.bufferData(kind, body, gl.STATIC_DRAW); held[name] = body; } };
  return (mesh, eye, mixed, middle) => {
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.clearColor(...GROUND, 1);
    gl.enable(gl.DEPTH_TEST);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.useProgram(p.made);
    gl.uniformMatrix4fv(p.eye, false, eye);
    gl.uniform1f(p.mixed, mixed);
    gl.uniform2f(p.middle, ...middle);
    gl.uniform1f(p.step, 1 / (mesh.side - 1));
    for (const name of ["at", "one", "two"]) {
      fill(name, mesh[name]);
      gl.bindBuffer(gl.ARRAY_BUFFER, stores[name]);
      gl.enableVertexAttribArray(p[name]);
      gl.vertexAttribPointer(p[name], name === "at" ? 2 : 4, gl.UNSIGNED_SHORT, true, 0, 0);
    }
    fill("order", mesh.order, gl.ELEMENT_ARRAY_BUFFER);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, stores.order);
    gl.drawElements(gl.TRIANGLES, mesh.order.length, gl.UNSIGNED_SHORT, 0);
  };
}
