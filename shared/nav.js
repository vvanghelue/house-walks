// Walking on several levels: a grid with the height of every floor, stair and patch of ground a visitor can stand on (made by web_nav.py),
// and a coarse block model of the house that stops the pointer and the teleport arc.
export function gridWalk({ man, arr, F, groundH }) {
  const { n, layers, step, z } = man.nav, H = arr(Int16Array, z), X0 = man.centre[0] - man.near, Y0 = man.centre[1] - man.near, NONE = -32768, RISE = man.nav.rise ?? .95;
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
        // a wall or a door: stand in front of it, on the floor below that point
        const l = Math.hypot(d.x, d.z) || 1, bx = -d.x / l, by = d.z / l;
        for (const r of [.7, 1.2, 1.8, 2.5, 3.5]) for (const a of [0, .4, -.4, .8, -.8, 1.2, -1.2]) {
          const c = Math.cos(a), s = Math.sin(a), p = x + r * (bx * c - by * s), q = y + r * (bx * s + by * c), w = best(p, q, (v) => v <= h + .5 && h - v < 12 ? h - v : 1e9); if (!Number.isNaN(w)) return out(p, q, w);
        }
        return null;
      }
      was = h;
    }
    return null;
  }
  const blocked = (x, y, h) => solid(x, y, h) && Number.isNaN(close(x, y, h - .3, .7));

  // ---------------------------------------------------------------- the way to a place that cannot be reached in a straight line (metres, A* on the grid)
  const R = Math.round(RISE * F * 1000), size = n * n * layers; let cost, from, seen, run = 0;
  const node = (x, y, h) => { const k = at(x, y); let b = -1, s = R; if (k >= 0) for (let l = 0; l < layers && H[k + l] !== NONE; l++) { const d = Math.abs(H[k + l] - h * F * 1000); if (d <= s) { s = d; b = k + l; } } return b; };
  const next = (c, di, dj) => {                    // the place reached from c one cell further
    const k = Math.floor(c / layers), i = Math.floor(k / n) + di, j = k % n + dj; if (i < 0 || j < 0 || i >= n || j >= n) return -1;
    const q = (i * n + j) * layers; let b = -1, s = R + 1; for (let l = 0; l < layers && H[q + l] !== NONE; l++) { const d = Math.abs(H[q + l] - H[c]); if (d < s) { s = d; b = q + l; } } return b;
  };
  const point = (c) => { const k = Math.floor(c / layers); return { x: (X0 + (Math.floor(k / n) + .5) * step), z: -(Y0 + (k % n + .5) * step), h: H[c] / 1000 / F }; };
  function straight(a, b) {                        // can one walk from a to b without turning, and end on the right floor?
    const l = Math.hypot(b.x - a.x, b.z - a.z), m = Math.ceil(l / .06), nx = -(b.z - a.z) / (l || 1) * .1, nz = (b.x - a.x) / (l || 1) * .1; let h = a.h;
    for (let i = 1; i <= m; i++) {
      const x = a.x + (b.x - a.x) * i / m, z = a.z + (b.z - a.z) * i / m; if (!free(x / F, -z / F, h)) return false;
      if (i < m && l > .5 && (!free((x + nx) / F, -(z + nz) / F, h) || !free((x - nx) / F, -(z - nz) / F, h))) return false;
      h = surface(x / F, -z / F, h);
    }
    return Math.abs(h - b.h) < RISE;
  }
  function route(a, b) {                           // a, b: { x, z, h }. Returns the points to walk through; ends at the nearest reachable place
    if (straight(a, b)) return [b];
    const s = node(a.x / F, -a.z / F, a.h), g = node(b.x / F, -b.z / F, b.h); if (s < 0 || g < 0) return [b];
    if (!cost) { cost = new Float32Array(size); from = new Int32Array(size); seen = new Uint16Array(size); }
    if (++run > 32000) { seen.fill(0); run = 1; }  // seen: 2 run = reached, 2 run + 1 = done
    const gk = Math.floor(g / layers), gi = Math.floor(gk / n), gj = gk % n, left = (c) => { const k = Math.floor(c / layers); return Math.hypot(Math.floor(k / n) - gi, k % n - gj); };
    const heap = [], key = []; const push = (c, v) => { let i = heap.length; heap.push(c); key.push(v); while (i) { const p = i - 1 >> 1; if (key[p] <= v) break; heap[i] = heap[p]; key[i] = key[p]; i = p; } heap[i] = c; key[i] = v; };
    const pop = () => { const r = heap[0], c = heap.pop(), v = key.pop(), m = heap.length; if (m) { let i = 0; for (;;) { let k = 2 * i + 1; if (k >= m) break; if (k + 1 < m && key[k + 1] < key[k]) k++; if (key[k] >= v) break; heap[i] = heap[k]; key[i] = key[k]; i = k; } heap[i] = c; key[i] = v; } return r; };
    cost[s] = 0; from[s] = -1; seen[s] = 2 * run; push(s, left(s)); let end = s, near = left(s);
    while (heap.length) {
      const c = pop(); if (seen[c] === 2 * run + 1) continue; seen[c] = 2 * run + 1; if (c === g) { end = c; break; }
      const e = left(c); if (e < near) { near = e; end = c; }
      const side = [next(c, 1, 0), next(c, -1, 0), next(c, 0, 1), next(c, 0, -1)], tight = 1 + .6 * side.filter((q) => q < 0).length;       // keep off the walls
      const go = (q, d) => { if (q < 0 || seen[q] === 2 * run + 1) return; const v = cost[c] + d * tight; if (seen[q] === 2 * run && cost[q] <= v) return; seen[q] = 2 * run; cost[q] = v; from[q] = c; push(q, v + left(q)); };
      for (const q of side) go(q, 1);
      for (const [x, y, i, j] of [[0, 2, 1, 1], [0, 3, 1, -1], [1, 2, -1, 1], [1, 3, -1, -1]]) if (side[x] >= 0 && side[y] >= 0) go(next(c, i, j), 1.414);
    }
    const all = []; for (let c = end; c >= 0; c = from[c]) all.push(point(c)); all.reverse(); if (end === g) all.push(b);
    const out = []; let p = a, i = 0;              // keep only the turns
    while (i < all.length - 1) { let k = Math.min(all.length - 1, i + 160); while (k > i + 1 && !straight(p, all[k])) k -= k - i > 24 ? 8 : 1; p = all[k]; out.push(p); i = k; }
    return out.length ? out : [all[0]];
  }
  return { surface, free, pick, blocked, route };
}
