// Stahl House (Case Study House 22): what the shared viewer needs to know about it. Dimensions in feet: x east, y north, z = 0 on the floor slab.
import * as THREE from 'three/webgpu';
import { float, vec2, vec3, uv, texture, attribute, positionWorld, positionLocal, normalWorld, cameraPosition, mix, abs, clamp, min, max, exp, pow, smoothstep, step, floor, hash, sin, time, dot, normalize, reflect, reflector, varying } from 'three/tsl';
import { gridWalk } from '../shared/nav.js';

export const title = 'Stahl House', loading = 'Loading the house, the city and their light', exposure = [1.40, 4.60], tiles = 'joinery|concrete|terrace|pooltile|bluetile|boulder|bark|mulch|pebble', metals = ['Chrome', 'Sink steel', 'Mirror'], twoSided = ['Curtain', 'Frosted panel', 'White cord'];
export const room = { x: [40.1, 59.9], y: [.1, 21.2], z: [0, 9.9], eye: [50, 9, 5] }, horizon = 1 / 6, horizonTop = .75, glow = .07;
// the other rooms: [x0, x1, y0, y1, z0, z1]
export const halls = [[40.1, 59.9, 21.2, 49.9, 0, 10], [.4, 59.8, 50.1, 69.5, 0, 10]];
const WATER = -.42, F = .3048, POOL = [[0, 20, 17.6, 29.7], [0, 35, 29.7, 42.25], [.1, 10, 42.25, 49.7], [30, 35, 42.25, 49.7]];

const detail = ({ T, S, dec }, name, uv) => dec(texture(T[name], uv), S(name));      // mean 1
// a texture on a rough surface: from above, and from the side
const wrapped = (K, name, size, w = positionWorld, n = abs(normalWorld)) => {
  if (K.LITE) return detail(K, name, mix(vec2(w.x.add(w.z.mul(.8)), w.y), w.xz, step(.7, n.y)).div(size));   // one read is enough in the headset
  const top = detail(K, name, w.xz.div(size)), side = detail(K, name, vec2(w.x.add(w.z.mul(.8)).div(size), w.y.div(size)));
  return mix(side, top, smoothstep(.55, .85, n.y));
};

// small repeating picture of waves: slopes in r and g
let waves = null;
function waterTexture() {
  if (waves) return waves;
  const n = 256, d = new Uint8Array(n * n * 4), v = new Float32Array(n * n * 2); let seed = 11, top = 0; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const wave = Array.from({ length: 34 }, () => { const k = 1 + Math.floor(rnd() ** 1.7 * 13), a = rnd() * 6.283, x = Math.round(k * Math.cos(a)), y = Math.round(k * Math.sin(a)); return [x, y, rnd() * 6.283, 1 / (1 + Math.hypot(x, y)) ** 1.05]; });
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    let a = 0, b = 0; for (const [x, y, f, w] of wave) { const q = Math.cos((x * i + y * j) / n * 6.28319 + f) * w; a += q * x; b += q * y; }
    v[(j * n + i) * 2] = a; v[(j * n + i) * 2 + 1] = b; top = Math.max(top, Math.abs(a), Math.abs(b));
  }
  for (let i = 0; i < n * n; i++) { d[i * 4] = 127.5 + 127 * v[i * 2] / top; d[i * 4 + 1] = 127.5 + 127 * v[i * 2 + 1] / top; d[i * 4 + 3] = 255; }
  const t = new THREE.DataTexture(d, n, n, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return waves = t;
}

export function materials(K) {
  const { both, wood, flat, LITE, still } = K, plain = (...c) => () => [flat(...c), 0, 0], shiny = (f0, blur, ...c) => () => [flat(...c), f0, blur], W = waterTexture(), now = still ? float(0) : time;
  // under water: red fades first, and the waves draw moving lines of light
  const under = (c) => () => {
    const p = positionWorld, d = max(float(WATER * F).sub(p.y), 0), a = c().mul(exp(d.mul(vec3(-.80, -.13, -.085))));
    if (LITE) return [a, 0, 0];
    const q = p.xz.add(p.y.mul(.6)), n1 = texture(W, q.div(2.3).add(now.mul(.021))).r, n2 = texture(W, q.div(1.8).sub(now.mul(vec2(.025, .013)))).g, k = pow(clamp(float(1).sub(abs(n1.add(n2).sub(1)).mul(5.5)), 0, 1), 3);
    return [a.mul(mix(1, k.mul(.75).add(.90), smoothstep(0, .5, d))), 0, 0];
  };
  const wool = (...c) => plain(...c);
  return {
    'Taupe steel': () => [flat(.235, .195, .170), .03, 4, undefined, smoothstep(.5, .9, normalWorld.y).oneMinus()],   // narrow ledges at the foot of the walls mirror the wall, not the sky
     'Cream steel': plain(.60, .55, .47), 'Roof deck': plain(.60, .57, .52), 'Wall deck': plain(.265, .235, .205), 'Roof gravel': plain(.42, .40, .37),
    'White paint': plain(.77, .745, .70), 'White ceiling': plain(.78, .77, .74), 'Outside plaster': plain(.62, .575, .51), 'Hood panel': plain(.80, .79, .765),
    'Concrete floor': () => [wood('concrete', 8, 8), .04, 2.6], 'Concrete terrace': () => [wood('terrace', 8, 8), 0, 0], 'Rough concrete': () => [flat(.33, .30, .265).mul(mix(vec3(1), detail(K, 'boulder', K.tuv.div(2)), .3)), 0, 0],
    'Pool plaster': under(() => flat(.46, .70, .74)), 'Pool tiles': under(() => wood('pooltile', .8, .8)), 'Blue mosaic': () => [wood('bluetile', .4, .4), .04, 2],
    'Mahogany': () => [wood('joinery', .9, 1.8), .04, 3], 'Firewood': plain(.21, .135, .080), 'Soil': plain(.060, .042, .030), 'Soot': plain(.020, .018, .017), 'White laminate': shiny(.04, 1.5, .80, .79, .75), 'Black lacquer': shiny(.04, 3, .022, .020, .019), 'Cabinet inside': plain(.030, .024, .020),
    'White steel': shiny(.04, 3, .76, .75, .72), 'Chrome': shiny(.55, 1.2, .05, .05, .05), 'Sink steel': shiny(.35, 3, .06, .06, .06), 'Mirror': shiny(.85, 0, .005, .005, .005), 'Ceramic': shiny(.045, 1, .80, .79, .76), 'White ceramic': shiny(.045, 2, .78, .765, .73), 'Blue glaze': shiny(.05, 1, .050, .175, .300),
    'Red enamel': shiny(.045, 2, .46, .045, .025), 'Pink enamel': shiny(.045, 2, .70, .40, .37), 'Dark glass': shiny(.05, .6, .014, .013, .013), 'Frosted panel': shiny(.04, 3, .50, .47, .42),
    'Mustard wool': wool(.62, .365, .050), 'Orange wool': wool(.62, .175, .045), 'Navy wool': wool(.045, .070, .185), 'Grey tweed': wool(.52, .51, .48), 'White linen': wool(.76, .74, .70), 'White cord': wool(.72, .70, .65), 'Curtain': wool(.70, .66, .58),
    'Rug rust': wool(.42, .175, .052), 'Rug gold': wool(.56, .325, .085), 'Rug brown': wool(.255, .130, .055), 'Straw mat': wool(.40, .335, .160),
    'Slope plaster 1': plain(.55, .51, .44), 'Slope roof': plain(.40, .37, .33), 'Slope windows': () => [flat(.05, .06, .07), .04, 1, both(vec3(0), vec3(.3, .21, .114))],
    'Luminous ceiling': () => [flat(.8, .8, .78), 0, 0, both(vec3(.55, .53, .495), vec3(3.6, 3.49, 3.24))], 'Globe glass': () => [flat(.8, .8, .78), 0, 0, both(vec3(.22, .18, .123), vec3(3.2, 2.62, 1.79))], 'Embers': () => [flat(.8, .8, .78), 0, 0, both(vec3(.2, .06, .01), vec3(14, 4.2, .7))],
  };
}

// headset and phone: fewer, larger leaves
export const leafSize = 1.12, leafLod = [3.5, 9], leafMin = .22, leafShare = (x, y, h) => zone(x, y, h) ? .7 : .9;
// pebbles where the ground is pale grey, earth elsewhere
export const ground = (K, soil) => {
  const a = K.dec(texture(K.T.albedo, K.groundUV(positionWorld)), K.S('albedo')), g = smoothstep(.60, .72, a.b.div(a.r.add(.001))).mul(smoothstep(.13, .20, a.g));
  return soil.mul(mix(vec3(1), mix(wrapped(K, 'mulch', 1.6), wrapped(K, 'pebble', 1.6), g), .85));
};

export function scenery(K) {
  const { arr, man, scene, LITE, still, paint, both, dec, lit, litLod, dirUV, lum, uEye, uDusk } = K, LO = vec3(...man.box[0]), SPAN = vec3(...man.box[1].map((v, i) => v - man.box[0][i])), now = still ? float(0) : time;
  // rough stones, thick leaves and dry grass: colour and light per vertex
  for (const [n, grain] of [['rock', true], ['blade', false], ['straw', false]]) {
    const b = man[n], s = man.light[n], g = new THREE.BufferGeometry(), m = new THREE.MeshBasicNodeMaterial({ side: grain ? THREE.FrontSide : THREE.DoubleSide });
    for (const [k, C, name] of [['pos', Uint16Array, 'position'], ['nor', Int8Array, 'normal'], ['day', Uint8Array, 'day'], ['dusk', Uint8Array, 'dusk']]) g.setAttribute(name, new THREE.BufferAttribute(arr(C, b[k]), 4, true));
    g.setIndex(new THREE.BufferAttribute(arr(Uint32Array, b.idx), 1)); const c = varying(both(dec(attribute('day', 'vec4'), s[0]), dec(attribute('dusk', 'vec4'), s[1])));
    m.positionNode = attribute('position', 'vec4').xyz.mul(SPAN).add(LO); m.colorNode = paint(grain ? c.mul(mix(vec3(1), wrapped(K, 'boulder', 1.4), .7)) : c);
    const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.matrixAutoUpdate = false; scene.add(o);
  }
  {                                                // at infinity: sky and hills all around, and Los Angeles in a finer picture (azimuth 75 to 285 degrees)
    const A = LITE ? 120 : 180, N = LITE ? 40 : 72, g = new THREE.BufferGeometry(), pos = [], a1 = [], a2 = [], ix = [], rad = Math.PI / 180;
    for (let j = 0; j <= N; j++) for (let i = 0; i <= A; i++) {
      const e = -35 + 125 * (j / N) ** 1.6, a = 360 * i / A; pos.push(Math.cos(e * rad) * Math.sin(a * rad), Math.sin(e * rad), -Math.cos(e * rad) * Math.cos(a * rad)); a1.push(a / 360 + .5, (e + 35) / 125); a2.push((a - 75) / 210, (e + 32) / 37);
      if (i < A && j < N) { const k = j * (A + 1) + i; ix.push(k, k + 1, k + A + 1, k + 1, k + A + 2, k + A + 1); }
    }
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(a1, 2)); g.setAttribute('city', new THREE.Float32BufferAttribute(a2, 2)); g.setIndex(ix);
    const m = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide }), q = attribute('city', 'vec2'), k = smoothstep(.002, .02, q.x).mul(smoothstep(.98, .998, q.x).oneMinus()).mul(smoothstep(.01, .05, q.y)).mul(smoothstep(.90, .985, q.y).oneMinus());
    let c = lit('city', q); if (!LITE && !still) { const r = floor(q.mul(vec2(2730, 480))), h = hash(r.x.add(r.y.mul(2730))); c = c.mul(float(1).sub(sin(now.mul(h.mul(3).add(1.5)).add(h.mul(90))).mul(.5).add(.5).mul(.45).mul(uDusk).mul(smoothstep(.5, 1.6, lum(c))))); }     // the lights twinkle
    m.positionNode = positionLocal.mul(150).add(uEye); m.colorNode = paint(mix(lit('far', uv()), c, k));
    const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.renderOrder = LITE ? 4.5 : 0; scene.add(o);
  }
  {                                                // the pool: still water that mirrors the house
    const g = new THREE.BufferGeometry(), pos = [], ix = []; for (const [a, b, c, d] of POOL) { const k = pos.length / 3; for (const [x, y] of [[a, c], [b, c], [b, d], [a, d]]) pos.push(x * F, WATER * F, -y * F); ix.push(k, k + 1, k + 2, k, k + 2, k + 3); }
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(pos.map((_, i) => i % 3 === 1 ? 1 : 0), 3)); g.setIndex(ix);
    const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false }), W = waterTexture(), p = positionWorld, far = p.sub(cameraPosition).length();
    const n1 = texture(W, p.xz.div(4.1).add(now.mul(vec2(.011, .007)))).rg, n2 = texture(W, p.xz.div(1.7).sub(now.mul(vec2(.017, -.012)))).rg, s = n1.add(n2.mul(.5)).sub(.75).mul(float(.060).div(far.mul(.03).add(1)));
    const n = normalize(vec3(s.x, 1, s.y)), v = normalize(p.sub(cameraPosition)), fr = pow(float(1).sub(clamp(dot(n, v).negate(), 0, 1)), 5).mul(.96).add(.035), al = fr.add(float(1).sub(fr).mul(.05)); let R;
    if (LITE) {                                    // a picture taken from the middle of the pool, put back on the two glass walls
      const r = reflect(v, n), D = vec3(r.x, abs(r.y).add(.004), r.z), C = vec3(15 * F, .5 * F, -30 * F), lo = vec3(-80 * F, -40 * F, -50 * F), hi = vec3(40 * F, 90 * F, 110 * F), t = max(lo.sub(p).div(D), hi.sub(p).div(D)), k = min(t.x, min(t.y, t.z));
      R = litLod('envpool', dirUV(normalize(p.add(D.mul(k)).sub(C))), 0);
    } else {
      const mirror = reflector({ resolutionScale: .6, bounces: false }); mirror.target.rotateX(-Math.PI / 2); mirror.target.position.y = WATER * F; mirror.target.updateMatrixWorld(true); scene.add(mirror.target); mirror.uvNode = mirror.uvNode.add(s.mul(vec2(1, .9))); R = mirror.rgb;
    }
    m.colorNode = paint(R.mul(fr).div(al), al); const o = new THREE.Mesh(g, m); o.matrixAutoUpdate = false; o.renderOrder = 4.8; g.computeBoundingSphere(); scene.add(o);
  }
}

// ------------------------------------------------------------------ walking
export const walk = (K) => gridWalk(K);
export const views = [
  ['Pool', [-1.6, 32.2], [46, 18], -.02, -.3], ['Glass corner', [36.8, 11.7], [50, -8], .03, -.3], ['Living room', [44.9, 13.6], [55, -4], -.02, 0], ['Hearth', [42.4, 27.4], [53, 9], -.02, 0], ['Kitchen', [43.4, 44.2], [53, 34], -.05, 0],
  ['Terrace', [23, 45.6], [47, 14], -.04, 0], ['Entry', [-5.4, 47], [40, 39], -.02, 0], ['Bedroom', [24.4, 64.6], [32.5, 45], -.03, 0], ['Street', [-17, 88], [14, 64], .02, -.8],
];
// [x0, x1, y0, y1, floor, ceiling, gain by day, gain at dusk]: the eye opens in the rooms by day. First match wins.
const ZONES = [[40, 60, 0, 50, -.5, 11, 1.5, .85], [40, 60, 50, 53, -.5, 11, 1.7, .85], [40, 60, 53, 69.7, -.5, 11, 2.6, .85], [0, 40, 64.8, 69.7, -.5, 11, 2.6, .85], [.3, 40, 50, 69.7, -.5, 11, 1.8, .85], [-20, 0, 50, 70, -.5, 11, 1.15, 1]];
const zone = (x, y, h) => ZONES.find(([a, b, c, d, u, v]) => x > a && x < b && y > c && y < d && h > u && h < v);
export function eye(x, y, h, dusk) { const z = zone(x, y, h); return z ? z[6] + (z[7] - z[6]) * dusk : 1; }
