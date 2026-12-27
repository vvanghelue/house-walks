// Walking on several levels: a grid with the height of every floor, stair and patch of ground a visitor can stand on (made by web_nav.py),
// and a coarse block model of the house that stops the pointer and the teleport arc.
export function gridWalk({ man, arr, F, groundH }) {
  const { n, layers, step, z } = man.nav, H = arr(Int16Array, z), X0 = man.centre[0] - man.near, Y0 = man.centre[1] - man.near, NONE = -32768, RISE = .95;
  const B = man.solid, bits = arr(Uint8Array, B.bits), [NX, NY, NZ] = B.dim;
  const at = (x, y) => { const i = Math.floor((x * F - X0) / step), j = Math.floor((y * F - Y0) / step); return i < 0 || j < 0 || i >= n || j >= n ? -1 : (i * n + j) * layers; };
  const best = (x, y, ok) => { const k = at(x, y); let b = NaN, s = 1e9; if (k >= 0) for (let l = 0; l < layers; l++) { if (H[k + l] === NONE) break; const v = H[k + l] / 1000 / F, d = ok(v); if (d < s) { s = d; b = v; } } return b; };
  // the highest level at (x, y) that can be stepped on from height h (feet)
  const surface = (x, y, h = 0) => best(x, y, (v) => v <= h + RISE ? h + RISE - v : 1e9);
  const close = (x, y, h, r) => best(x, y, (v) => Math.abs(v - h) <= r ? Math.abs(v - h) : 1e9);
  const free = (x, y, h) => !Number.isNaN(close(x, y, h, RISE));
  const solid = (x, y, h) => { const i = Math.floor((x * F - B.lo[0]) / B.step), j = Math.floor((y * F - B.lo[1]) / B.step), k = Math.floor((h * F - B.lo[2]) / B.step); if (i < 0 || j < 0 || k < 0 || i >= NX || j >= NY || k >= NZ) return false; const q = (i * NY + j) * NZ + k; return (bits[q >> 3] >> (q & 7) & 1) === 1; };
  function pick(o, d) {                            // follow the pointer to the first place to stand on
    let was = o.y / F;
    for (let t = .3; t < 60; t += .06) {
      const x = (o.x + d.x * t) / F, y = -(o.z + d.z * t) / F, h = (o.y + d.y * t) / F, v = close(x, y, (was + h) / 2, Math.abs(was - h) / 2 + .02), out = (a, b, c) => ({ x: a * F, z: -b * F, y: c * F });
      if (!Number.isNaN(v)) return out(x, y, v);
      if (solid(x, y, h) || h < groundH(x, y)) {
        for (const r of [0, .5, 1]) for (let a = 0; a < (r ? 8 : 1); a++) { const p = x + r * Math.cos(a * .785), q = y + r * Math.sin(a * .785), w = close(p, q, h, 1); if (!Number.isNaN(w)) return out(p, q, w); }
        return null;
      }
      was = h;
    }
    return null;
  }
  const blocked = (x, y, h) => solid(x, y, h) && Number.isNaN(close(x, y, h - .3, .7));
  return { surface, free, pick, blocked };
}
