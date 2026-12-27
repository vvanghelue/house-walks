// Final geometry files: node web_pack.mjs [data dir]   (after web_export.py; needs the meshoptimizer package)
// Reads bake/man.json + tex.json + geometry.bin, writes scene.json + geometry.json (branches simplified) and, for headsets and phones, scene-vr.json + geometry-vr.json:
// fewer leaves, simpler branches, rocks and ground cover, everything outdoors cut into 16 m cells that can be culled and thinned.
import fs from 'node:fs'; import zlib from 'node:zlib'; import { fileURLToPath } from 'node:url'; import path from 'node:path';
import { MeshoptSimplifier as MS } from 'meshoptimizer';
import { grade } from '../../shared/grade.js';
await MS.ready;
const E_DAY = 2.46, E_DUSK = 6.06;                 // exposure of fallingwater/house.js
const HERE = path.dirname(fileURLToPath(import.meta.url)), BK = path.join(HERE, 'bake/'), D = path.resolve(process.argv[2] ?? path.join(HERE, '../../fallingwater/data')) + '/';
const man = JSON.parse(fs.readFileSync(BK + 'man.json')); man.tex = JSON.parse(fs.readFileSync(BK + 'tex.json'));
const z = fs.readFileSync(BK + 'geometry.bin'), bin = z.buffer.slice(z.byteOffset, z.byteOffset + z.length);
let parts = [], at = 0;
const put = (a) => {                               // [byte offset, element count], 4-byte aligned
  const o = at, b = Buffer.from(a.buffer, a.byteOffset, a.byteLength), pad = (4 - (b.length % 4)) % 4;
  parts.push(b, Buffer.alloc(pad)); at += b.length + pad; return [o, a.length];
};
const get = (C, [o, n]) => new C(bin, o, n);
let seed = 7; const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
const CELL = 26, KEEP = { leaf: .29, rhodo: .27, fern: .26, litter: .3 }, [LO, HI] = man.box, dec = (v, a) => LO[a] + v / 65535 * (HI[a] - LO[a]);
const FIELD = { pos: Uint16Array, nor: Int8Array, day: Uint8Array, dusk: Uint8Array, idx: Uint32Array, uv: Float32Array, fade: Uint8Array, quat: Int8Array };
const copy = (o, special = {}) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, Array.isArray(v) && (special[k] ?? FIELD[k]) ? put(get(special[k] ?? FIELD[k], v)) : v]));
const F3 = { pos: Float32Array };
const common = (o) => { o.stones = man.stones.map((c) => c.merged ? { n: c.n, sphere: c.sphere, a: put(c.merged[0]), b: put(c.merged[1]), c: put(c.merged[2]), uv: put(c.merged[3]) } : ({ ...c, a: put(get(Float32Array, c.a)), b: put(get(Uint8Array, c.b)), c: put(get(Float32Array, c.c)), uv: put(get(Uint16Array, c.uv)) }));
  o.height = { ...man.height, z: put(get(Uint16Array, man.height.z)) }; o.water = man.water.map((w) => copy(w, F3)); o.fall = copy(man.fall); o.foam = copy(man.foam, F3);
  o.nav = { ...man.nav, z: put(get(Int16Array, man.nav.z)) }; o.solid = { ...man.solid, bits: put(get(Uint8Array, man.solid.bits)) }; };
const slim = (m, share, error) => {         // simplified copy without its unused vertices
  const p = get(Uint16Array, m.pos), n = p.length / 4, V = new Float32Array(n * 3); for (let i = 0; i < n; i++) for (let a = 0; a < 3; a++) V[i * 3 + a] = dec(p[i * 4 + a], a);
  const src = get(Uint32Array, m.idx), ix = MS.simplify(src, V, 3, Math.floor(src.length * share / 3) * 3, error, ['ErrorAbsolute'])[0], map = new Int32Array(n).fill(-1), used = [], idx = new Uint32Array(ix.length);
  ix.forEach((v, i) => { if (map[v] < 0) { map[v] = used.length; used.push(v); } idx[i] = map[v]; });
  const pick = (C, r) => { const a = get(C, r), d = new C(used.length * 4); used.forEach((i, j) => { for (let q = 0; q < 4; q++) d[j * 4 + q] = a[i * 4 + q]; }); return put(d); };
  console.log('  ', src.length / 3, '->', ix.length / 3, 'triangles'); return { pos: pick(Uint16Array, m.pos), nor: pick(Int8Array, m.nor), day: pick(Uint8Array, m.day), dusk: pick(Uint8Array, m.dusk), idx: put(idx) };
};
const save = (o, name) => { const text = JSON.stringify(zlib.gzipSync(Buffer.concat(parts), { level: 9 }).toString('base64')); fs.writeFileSync(D + `geometry${name}.json`, text); o.bytes = text.length; fs.writeFileSync(D + `scene${name}.json`, JSON.stringify(o)); console.log(`geometry${name}.json`, (text.length / 1e6).toFixed(1), 'MB'); parts = []; at = 0; };

{                                                  // computers
  const o = { ...man, mesh: man.mesh.map((m) => ({ ...m, pos: put(get(Float32Array, m.pos)), nor: put(get(Int8Array, m.nor)), luv: put(get(Uint16Array, m.luv)), tuv: put(get(Float32Array, m.tuv)), idx: put(get(Uint32Array, m.idx)) })) };
  common(o); o.rock = copy(man.rock); o.leaf = Object.fromEntries(Object.entries(man.leaf).map(([k, b]) => [k, copy(b)])); o.wood = slim(man.wood, .38, .006); save(o, '');
}
const out = { ...man, vr: true };

{                                                  // headset: neighbouring groups of stones share one draw, every draw costs processor time
  const near = new Map(), join = (C, k, g) => { const p = g.map((s) => get(C, s[k])), d = new C(p.reduce((n, a) => n + a.length, 0)); let i = 0; for (const a of p) { d.set(a, i); i += a.length; } return d; };
  for (const s of man.stones) { const k = [0, 1, 2].map((a) => Math.floor(s.sphere[a] / [5, 5, 5][a])).join(); (near.get(k) ?? near.set(k, []).get(k)).push(s); }
  man.stones = [...near.values()].map((g) => {
    const lo = [0, 1, 2].map((a) => Math.min(...g.map((s) => s.sphere[a] - s.sphere[3]))), hi = [0, 1, 2].map((a) => Math.max(...g.map((s) => s.sphere[a] + s.sphere[3]))), c = lo.map((v, a) => (v + hi[a]) / 2);
    return { n: g.reduce((n, s) => n + s.n, 0), merged: [join(Float32Array, 'a', g), join(Uint8Array, 'b', g), join(Float32Array, 'c', g), join(Uint16Array, 'uv', g)], sphere: [...c, Math.max(...g.map((s) => Math.hypot(...c.map((v, a) => v - s.sphere[a])) + s.sphere[3]))] };
  });
  console.log('stones in', man.stones.length, 'groups');
}
common(out);
{                                                  // headset: the ground with triangles only where it bends (the grid of the viewer, every second height)
  const { n, lo, hi } = man.height, h = get(Uint16Array, man.height.z), m = (n - 1) / 2 + 1, R = man.near, V = new Float32Array(m * m * 3), I = new Uint32Array((m - 1) ** 2 * 6); let o = 0;
  for (let j = 0; j < m; j++) for (let i = 0; i < m; i++) V.set([2 * R * i / (m - 1), (lo + h[(n - 1 - j * 2) * n + i * 2] / 65535 * (hi - lo)), 2 * R * j / (m - 1)], (j * m + i) * 3);
  for (let j = 0; j < m - 1; j++) for (let i = 0; i < m - 1; i++) { const a = j * m + i, b = a + m; I.set([a, b, a + 1, b, b + 1, a + 1], o); o += 6; }   // same corners as PlaneGeometry
  const s = MS.simplify(I, V, 3, 3 * 20000, .05, ['ErrorAbsolute', 'LockBorder'])[0]; out.height.idx = put(s); console.log('ground', I.length / 3, '->', s.length / 3, 'triangles');
}
out.rock = slim(man.rock, .5, .03);
const SIMPLER = { 'Cream wool': .5, 'Red wool': .5, 'Gold wool': .5 };
let tris = 0;
out.mesh = man.mesh.map((m) => {
  const pos = get(Float32Array, m.pos); let idx = get(Uint32Array, m.idx);
  if (SIMPLER[m.mat]) idx = MS.simplify(idx, pos, 3, Math.floor(idx.length * SIMPLER[m.mat] / 3) * 3, .02)[0];
  tris += idx.length / 3;
  return { ...m, pos: put(pos), nor: put(get(Int8Array, m.nor)), luv: put(get(Uint16Array, m.luv)), tuv: put(get(Float32Array, m.tuv)), idx: put(idx) };
});
console.log('house', tris, 'triangles');

const sphere = (lo, hi, r) => [...lo.map((v, a) => (v + hi[a]) / 2), Math.hypot(...lo.map((v, a) => hi[a] - v)) / 2 + r].map((v) => +v.toFixed(2));
out.leaf = {};
for (const [k, b] of Object.entries(man.leaf)) {
  const src = { pos: get(Uint16Array, b.pos), quat: get(Int8Array, b.quat), day: get(Uint8Array, b.day), dusk: get(Uint8Array, b.dusk) };
  for (let i = 0; i < b.n; i++) {                  // final display colours, so that the headset does not grade every leaf
    const t = src.day[i * 4 + 3] / 255 * .3 + .88;
    for (const [c, scale, E] of [[src.day, man.treeScale.leaf[0], E_DAY], [src.dusk, man.treeScale.leaf[1], E_DUSK]]) grade(...[0, 1, 2].map((a) => (c[i * 4 + a] / 255) ** 2.2 * scale * t * E)).forEach((v, a) => { c[i * 4 + a] = Math.round(Math.min(1, Math.max(0, v)) * 255); });
  }
  const cells = new Map();
  for (let i = 0; i < b.n; i++) {
    if (rnd() > KEEP[k]) continue;
    const key = k === 'litter' ? 0 : Math.floor(dec(src.pos[i * 4], 0) / CELL) + ',' + Math.floor(dec(src.pos[i * 4 + 2], 2) / CELL);
    (cells.get(key) ?? cells.set(key, []).get(key)).push(i);
  }
  const small = [...cells].filter(([, v]) => v.length < 3000);          // sparse border cells share one draw
  if (small.length > 1) { for (const [key] of small) cells.delete(key); cells.set('rest', small.flatMap(([, v]) => v)); }
  out.leaf[k] = [...cells.values()].map((v) => {
    for (let i = v.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [v[i], v[j]] = [v[j], v[i]]; }   // any prefix is an even sample
    const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9], r = { n: v.length };
    for (const i of v) for (let a = 0; a < 3; a++) { const x = dec(src.pos[i * 4 + a], a); lo[a] = Math.min(lo[a], x); hi[a] = Math.max(hi[a], x); }
    for (const n in src) { const d = new src[n].constructor(v.length * 4); v.forEach((i, j) => { for (let a = 0; a < 4; a++) d[j * 4 + a] = src[n][i * 4 + a]; }); r[n] = put(d); }
    r.sphere = sphere(lo, hi, .4); return r;
  });
  console.log(k, out.leaf[k].reduce((s, c) => s + c.n, 0), 'leaves in', out.leaf[k].length, 'cells');
}

{                                                  // wood: limbs simplified, twigs last in each cell so that they can be dropped with distance
  const w = man.wood, p = get(Uint16Array, w.pos), ix = get(Uint32Array, w.idx), nv = p.length / 4, V = new Float32Array(nv * 3);
  for (let i = 0; i < nv; i++) for (let a = 0; a < 3; a++) V[i * 3 + a] = dec(p[i * 4 + a], a);
  const par = Int32Array.from({ length: nv }, (_, i) => i), root = (a) => { while (par[a] !== a) a = par[a] = par[par[a]]; return a; };
  for (let i = 0; i < ix.length; i += 3) for (const j of [1, 2]) { const a = root(ix[i]), b = root(ix[i + j]); if (a !== b) par[b] = a; }
  const comp = new Map();
  for (let i = 0; i < ix.length; i += 3) { const r = root(ix[i]); (comp.get(r) ?? comp.set(r, []).get(r)).push(ix[i], ix[i + 1], ix[i + 2]); }
  const cells = new Map(), cell = (x, zz) => { const k = Math.floor(x / CELL) + ',' + Math.floor(zz / CELL); return cells.get(k) ?? cells.set(k, { limb: [], twig: [] }).get(k); };
  const limbs = [];
  for (const t of comp.values()) if (t.length > 9 * 3) for (const i of t) limbs.push(i); else { if (rnd() < .4) cell(V[t[0] * 3], V[t[0] * 3 + 2]).twig.push(t); }
  const s = MS.simplify(new Uint32Array(limbs), V, 3, Math.floor(limbs.length * .16 / 3) * 3, .010)[0];
  for (let i = 0; i < s.length; i += 3) cell(V[s[i] * 3], V[s[i] * 3 + 2]).limb.push(s[i], s[i + 1], s[i + 2]);
  const f = MS.simplify(s, V, 3, Math.floor(s.length * .35 / 3) * 3, .012)[0];   // for the cells far from the visitor
  for (const c of cells.values()) c.far = [];
  for (let i = 0; i < f.length; i += 3) cell(V[f[i] * 3], V[f[i] * 3 + 2]).far?.push(f[i], f[i + 1], f[i + 2]);
  const remap = new Int32Array(nv).fill(-1), used = [], all = [], use = (i) => { if (remap[i] < 0) { remap[i] = used.length; used.push(i); } all.push(remap[i]); };
  const chunks = [...cells.values()].map((c) => {
    c.twig.sort(() => rnd() - .5);
    const start = all.length, lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
    c.limb.forEach(use); const limb = all.length - start; c.twig.flat().forEach(use);
    for (let i = start; i < all.length; i++) for (let a = 0; a < 3; a++) { const x = V[used[all[i]] * 3 + a]; lo[a] = Math.min(lo[a], x); hi[a] = Math.max(hi[a], x); }
    return { start, limb, twig: all.length - start - limb, sphere: sphere(lo, hi, .1), c };
  });
  for (const k of chunks) { const at = all.length; k.c.far.forEach(use); k.far = [at, all.length - at]; delete k.c; }
  const pick = (C, r) => { const a = get(C, r), d = new C(used.length * 4); used.forEach((i, j) => { for (let q = 0; q < 4; q++) d[j * 4 + q] = a[i * 4 + q]; }); return put(d); };
  out.wood = { pos: pick(Uint16Array, w.pos), nor: pick(Int8Array, w.nor), day: pick(Uint8Array, w.day), dusk: pick(Uint8Array, w.dusk), idx: put(new Uint32Array(all)), chunks };
  console.log('wood', limbs.length / 3, '->', s.length / 3, 'near,', f.length / 3, 'far limb triangles, twigs', (all.length - s.length - f.length) / 3, 'in', chunks.length, 'cells');
}
save(out, '-vr');
