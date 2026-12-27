// Fallingwater: what the shared viewer needs to know about it. Dimensions in feet: x upstream along Bear Run, y towards the hillside, z = 0 on the living room floor.
import * as THREE from 'three/webgpu';
import { Fn, float, vec2, vec3, vec4, texture, attribute, positionWorld, normalWorld, cameraPosition, uniform, mix, pow, max, min, abs, clamp, smoothstep, step, floor, fract, normalize, dot, reflect, mod, sqrt, exp, time, varying } from 'three/tsl';
import { gridWalk } from '../shared/nav.js';

export const title = 'Fallingwater', loading = 'Loading the house, the forest and their light', exposure = [2.46, 6.06], tiles = 'walnut|concrete|stone|boulder|bark', twoSided = ['Coffer panel', 'Ochre concrete'];
export const room = { x: [12.6, 50.45], y: [.45, 45.2], z: [0, 7.6], eye: [33, 21, 4.6] }, horizon = .34;

const detail = ({ T, S, dec }, name, uv) => dec(texture(T[name], uv), S(name));      // mean 1
// a texture on a rough surface: from above, and from the side
const wrapped = (K, name, size, w = positionWorld, n = abs(normalWorld)) => {
  if (K.LITE) return detail(K, name, mix(vec2(w.x.add(w.z.mul(.8)), w.y), w.xz, step(.7, n.y)).div(size));   // one read is enough in the headset
  const top = detail(K, name, w.xz.div(size)), side = detail(K, name, vec2(w.x.add(w.z.mul(.8)).div(size), w.y.div(size)));
  return mix(side, top, smoothstep(.55, .85, n.y));
};

export function materials(K) {
  const { T, S, dec, both, wood, flat, tuv, luv } = K, concrete = () => dec(texture(T.concrete, tuv.div(4)), S('concrete')), flag = (g) => g === 'C' ? dec(texture(T.floor, luv), S('floor')) : flat(.150, .127, .096).mul(detail(K, 'stone', tuv.div(3)));
  const lamp = vec3(1, .74, .42);
  return {
    'Ochre concrete': () => [concrete(), .03, 4.5], 'Plaster': () => [flat(.68, .56, .41), 0, 0], 'Sandstone': () => [flat(.235, .200, .150).mul(detail(K, 'stone', tuv.div(3))), 0, 0], 'Sandstone courses': () => [flat(.235, .200, .150).mul(detail(K, 'stone', tuv.div(3))), 0, 0],
    'Mortar': () => [flat(.040, .034, .027), 0, 0], 'Waxed flagstone': (g) => [flag(g), .045, 2.6], 'Cork': (g) => [g === 'C' ? flag(g) : flat(.34, .21, .115), .03, 3.5], 'Roof gravel': (g) => [g === 'C' ? flag(g) : flat(.3, .29, .27), 0, 0],
    'Cherokee red steel': () => [flat(.175, .024, .016), .045, 2.8], 'Black walnut': () => [wood('walnut', .9, 1.8), .045, 2.4], 'Cream wool': () => [flat(.70, .62, .47), 0, 0], 'Red wool': () => [flat(.42, .045, .022), 0, 0], 'Gold wool': () => [flat(.62, .36, .07), 0, 0],
    'Red enamel': () => [flat(.33, .022, .014), .05, 1], 'Soot': () => [flat(.018, .016, .014), 0, 0], 'Wrought iron': () => [flat(.03, .028, .027), .05, 3], 'Books': () => [flat(.23, .10, .055), 0, 0], 'Ceramic': () => [flat(.62, .55, .42), .045, 1], 'Soil': () => [flat(.05, .034, .022), 0, 0],
    'Bark': () => [flat(.10, .085, .07), 0, 0], 'Coffer panel': () => [flat(.8, .7, .5), 0, 0, both(lamp.mul(.5), lamp.mul(4))],
  };
}

// headset and phone: fewer, larger leaves (fewer still seen through the windows); beyond a few metres a stone is only its front
export const leafSize = 1.1, leafLod = [3.5, 9], leafMin = .12, leafShare = (x, y, h) => indoors(x, y, h) ? .5 : .68;
const walls = [];
export const near = (x, y, z) => { for (const [g, s] of walls) g.setDrawRange(0, Math.hypot(s[0] - x, s[1] - y, s[2] - z) - s[3] > 3 ? 6 : Infinity); };

export const ground = (K, soil) => soil.mul(mix(vec3(1), wrapped(K, 'boulder', 3.2), .75));

// ------------------------------------------------------------------ masonry: 27 000 stones, one instance each
function masonry(K) {
  const { arr, man, scene, bound, lit, paint, F } = K, g0 = new THREE.BufferGeometry(), P = [], kind = [], ix = [];
  for (const [k, f] of [[[0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], [[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]], [[1, 0, 0], [1, 1, 0], [1, 1, 1], [1, 0, 1]], [[1, 1, 0], [0, 1, 0], [0, 1, 1], [1, 1, 1]], [[0, 1, 0], [0, 0, 0], [0, 0, 1], [0, 1, 1]]].entries()) { const o = P.length / 3; for (const v of f) { P.push(...v); kind.push([1, .42, .72, 1.3, .72][k]); } ix.push(o, o + 1, o + 2, o, o + 2, o + 3); }
  g0.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g0.setAttribute('kind', new THREE.Float32BufferAttribute(kind, 1)); g0.setIndex(ix);
  const m = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide }), q = attribute('position', 'vec3'), a = attribute('sa', 'vec4'), b = attribute('sb', 'vec4'), c = attribute('sc', 'vec2'), l = attribute('suv', 'vec4');
  const face = mod(floor(c.y), 4), turned = step(4, c.y), rnd = fract(c.y).div(.98), side = mod(face, 2).mul(2).sub(1), alongX = step(1.5, face);
  const relief = mix(mix(b.x, b.y, q.x), mix(b.w, b.z, q.x), q.y).mul(.3), off = c.x.add(side.mul(mix(float(-.05), relief, q.z)).mul(F)), u = a.x.add(q.x.mul(a.z)), z = a.y.add(q.y.mul(a.w));
  m.positionNode = mix(vec3(off, z, u.negate()), vec3(u, z, off.negate()), alongX);
  const luv = varying(vec2(mix(l.x, l.z, mix(q.x, q.y, turned)), mix(l.y, l.w, mix(q.y, q.x, turned))));
  const lo = vec3(.150, .128, .100), mid = vec3(.275, .235, .175), hi = vec3(.40, .345, .25), t = rnd.mul(.62).add(.2), tone = mix(mix(lo, mid, smoothstep(.12, .45, t)), hi, smoothstep(.45, .82, t));
  // a stone that stands out catches more light than one set back; each front leans a little
  const lean = b.w.add(b.z).sub(b.x).sub(b.y).mul(.35), shade = attribute('kind', 'float').mul(mix(float(.72), 1.08, smoothstep(0, .28, b.x.add(b.z).mul(.5)))).add(lean);
  const col = varying(mix(tone, vec3(.10, .085, .066), .25).mul(shade)), duv = varying(vec2(u.add(rnd.mul(17)), z.add(off))).div(2.4);
  m.colorNode = paint(col.mul(detail(K, 'stone', duv)).mul(lit('S', luv)));
  for (const s of man.stones) {
    const g = new THREE.InstancedBufferGeometry(); g.setIndex(g0.index); g.setAttribute('position', g0.attributes.position); g.setAttribute('kind', g0.attributes.kind); g.instanceCount = s.n;
    g.setAttribute('sa', new THREE.InstancedBufferAttribute(arr(Float32Array, s.a), 4)); g.setAttribute('sb', new THREE.InstancedBufferAttribute(arr(Uint8Array, s.b), 4, true)); g.setAttribute('sc', new THREE.InstancedBufferAttribute(arr(Float32Array, s.c), 2)); g.setAttribute('suv', new THREE.InstancedBufferAttribute(arr(Uint16Array, s.uv), 4, true));
    const o = new THREE.Mesh(g, m); o.matrixAutoUpdate = false; bound(o, s.sphere); scene.add(o); walls.push([g, s.sphere]);
  }
}

// small repeating pictures for the water: waves (slopes in r, g) and strands of falling water (b)
function waterTexture() {
  const n = 256, d = new Uint8Array(n * n * 4); let seed = 5; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const wave = Array.from({ length: 34 }, () => { const k = 1 + Math.floor(rnd() ** 1.6 * 15), a = rnd() * 6.283, x = Math.round(k * Math.cos(a)), y = Math.round(k * Math.sin(a)); return [x, y, rnd() * 6.283, 1 / (1 + Math.hypot(x, y)) ** .85]; });
  const strand = Array.from({ length: 60 }, () => { const x = 1 + Math.floor(rnd() ** 1.3 * 46), y = Math.floor(rnd() * 5) - 2; return [x, y, rnd() * 6.283, 1 / (3 + x) ** .55]; });
  const v = new Float32Array(n * n * 3); let top = [0, 0, 0];
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const p = (j * n + i) * 3, s = i / n * 6.28319, t = j / n * 6.28319; let a = 0, b = 0, c = 0;
    for (const [x, y, f, w] of wave) { const q = Math.cos(x * s + y * t + f) * w; a += q * x; b += q * y; } for (const [x, y, f, w] of strand) c += Math.sin(x * s + y * t + f + .8 * Math.sin(t + x)) * w;
    v[p] = a; v[p + 1] = b; v[p + 2] = c; for (let k = 0; k < 3; k++) top[k] = Math.max(top[k], Math.abs(v[p + k]));
  }
  for (let i = 0; i < n * n; i++) { for (let k = 0; k < 3; k++) d[i * 4 + k] = 127.5 + 127 * v[i * 3 + k] / top[k]; d[i * 4 + 3] = 255; }
  const t = new THREE.DataTexture(d, n, n, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}

export function scenery(K) {
  const { arr, man, scene, LITE, still, paint, both, dec, lit, litLod, dirUV, groundUV, heightTex, F } = K, LO = vec3(...man.box[0]), SPAN = vec3(...man.box[1].map((v, i) => v - man.box[0][i])), now = still ? float(0) : time, W = waterTexture();
  masonry(K);
  const geo = (b, attrs) => { const g = new THREE.BufferGeometry(); for (const [n, C, k, norm] of attrs) g.setAttribute(n === 'pos' ? 'position' : n === 'nor' ? 'normal' : n, k === 1 ? new THREE.BufferAttribute(Float32Array.from(arr(C, b[n]), (v) => v / 255), 1) : new THREE.BufferAttribute(arr(C, b[n]), k, norm)); g.setIndex(new THREE.BufferAttribute(arr(Uint32Array, b.idx), 1)); return g; };
  const baked = (s) => varying(both(dec(attribute('day', 'vec4'), s[0]), dec(attribute('dusk', 'vec4'), s[1]))), Q = [['pos', Uint16Array, 4, true], ['nor', Int8Array, 4, true], ['day', Uint8Array, 4, true], ['dusk', Uint8Array, 4, true]];
  const add = (g, m, order = 0) => { const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.matrixAutoUpdate = false; o.renderOrder = order; scene.add(o); return o; }, place = () => attribute('position', 'vec4').xyz.mul(SPAN).add(LO);
  {                                                // boulders and ledges: colour and light per vertex, grain from a texture
    const m = new THREE.MeshBasicNodeMaterial(); m.positionNode = place(); m.colorNode = paint(baked(man.light.rock).mul(mix(vec3(1), wrapped(K, 'boulder', 2.6), .85))); add(geo(man.rock, Q), m);
  }
  for (const [i, w] of man.water.entries()) {       // Bear Run: ripples carried downstream, the bed shows through where it is shallow
    const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false }), p = positionWorld, flow = [vec2(-.55, .16), vec2(-.20, .05), vec2(-.8, .35)][i].mul(now);
    const n1 = texture(W, p.xz.sub(flow).div(3.1)).rg, n2 = texture(W, p.xz.sub(flow.mul(1.7)).div(vec2(1.05, 1.35))).rg, far = p.sub(cameraPosition).length(), s = n1.add(n2.mul(.7)).sub(.85).mul(float(.42).div(far.mul(.05).add(1)));
    const n = normalize(vec3(s.x, 1, s.y)), v = normalize(p.sub(cameraPosition)), r = reflect(v, n), fr = pow(float(1).sub(clamp(dot(n, v).negate(), 0, 1)), 5).mul(.95).add(.03);
    const deep = max(p.y.sub(texture(heightTex, groundUV(p)).r), 0), body = float(1).sub(exp(deep.mul(-1.5))).mul(.94), al = fr.add(float(1).sub(fr).mul(body));
    const R = litLod(w.env, dirUV(vec3(r.x, abs(r.y).add(.01), r.z)), 1), soak = lit('ground', groundUV(p)).mul(vec3(.030, .036, .020));
    m.colorNode = paint(R.mul(fr).add(soak.mul(float(1).sub(fr)).mul(body)).div(al), al);
    add(geo(w, [['pos', Float32Array, 3]]), m, 4.8);
  }
  {                                                // the falls: strands that gather speed as they drop
    const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide }), t = attribute('uv', 'vec2'), h = t.y, fall = mix(h.mul(.22), sqrt(max(h, 0).mul(.204)), step(0, h));
    const a = texture(W, vec2(t.x.div(1.9), fall.sub(now).mul(.55))).b, b = texture(W, vec2(t.x.div(.63).add(.37), fall.sub(now.mul(1.07)).mul(.8))).b, k = a.mul(.6).add(b.mul(.4));
    m.positionNode = place(); m.colorNode = paint(baked(man.light.fall).mul(mix(vec3(.62, .70, .72), vec3(.92, .96, .97), smoothstep(.48, .66, k))), smoothstep(.40, .60, k).mul(.93).mul(attribute('fade', 'float')));
    add(geo(man.fall, [...Q, ['uv', Float32Array, 2], ['fade', Uint8Array, 1, true]]), m, 4.9);
  }
  {                                                // foam where the water lands
    const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false }), p = positionWorld, a = texture(W, p.xz.add(vec2(now.mul(.22), now.mul(.05))).div(1.5)), b = texture(W, p.xz.sub(vec2(now.mul(.17), now.mul(-.12))).div(.62)), f = attribute('fade', 'float');
    const k = a.r.mul(.4).add(b.g.mul(.35)).add(a.g.mul(.25)).add(f.mul(.34)); m.colorNode = paint(litLod('ground', groundUV(p), LITE ? 2 : 0).mul(vec3(.74, .80, .81)), smoothstep(.62, .80, k).mul(f).mul(.92));
    add(geo(man.foam, [['pos', Float32Array, 3], ['fade', Uint8Array, 1, true]]), m, 4.85);
  }
}

// ------------------------------------------------------------------ walking
export const walk = (K) => gridWalk(K);
export const views = [
  ['The falls', [-90, -58], [6, -1], .03, -22.9], ['Stream bed', [-31, -26], [17, 4], .24, -28.9], ['Bridge', [103, -4], [45, 18], 0, -.9], ['Entry', [46.5, 39.8], [41.5, 34.5], .02, -1.4], ['Living room', [45, 33.5], [19, 9.5], -.04, 0],
  ['Hearth', [33, 21], [14, 34], -.09, 0], ['Stream stair', [53.6, 11.2], [40, 11.3], .30, -9.65], ['Master terrace', [31, -2.5], [30, 40], .03, 9.2], ['Study', [12, 48], [5, 39], -.05, 17.3],
];
// [x0, x1, y0, y1, floor, gain by day, gain at dusk]: the eye opens in the rooms by day (most in the entry, a stone passage), closes in the lit rooms at dusk and on the sunny terraces. First match wins.
const ZONES = [
  [38.4, 51, 37.8, 47, -1.4, 5.5, .55], [2.8, 16.6, 38.4, 53.5, 17.3, 3, .55], [16.6, 43.5, 40.8, 53, 17.3, 3, .55], [12.6, 50.5, .5, 49.2, 0, 2.15, .55], [2.7, 14.7, 37.7, 53.6, 0, 2.15, .55],
  [14.6, 31.4, 23.6, 41.5, 9.2, 2.15, .55], [31.4, 51.9, 22.4, 50.5, 9.2, 2.15, .55], [14.6, 31.4, 41.5, 54.5, 9.2, 2.15, .55], [2.7, 14.6, 37, 53.6, 9.2, 2.15, .55], [33.9, 40.8, 50.5, 71.5, 9.2, 2.15, .55],
  [-14, 52, -18, 23.6, 9.2, .68, 1], [-20, 56, -22, 41, 17.3, .68, 1],
];
const zone = (x, y, h) => ZONES.find(([a, b, c, d, f]) => x > a && x < b && y > c && y < d && h > f - 1.6 && h < f + 7), indoors = (x, y, h) => (zone(x, y, h)?.[5] ?? 0) > 1;
export function eye(x, y, h, dusk) {
  const z = zone(x, y, h); return z ? z[5] + (z[6] - z[5]) * dusk : 1;
}
