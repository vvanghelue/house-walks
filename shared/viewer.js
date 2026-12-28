// The walk shared by every house: baked light (Blender Cycles) drawn with three.js / WebGPU (falls back to WebGL 2).
// A house gives its own module (house.js: materials, viewpoints, scenery, where to walk) and its data folder.
import * as THREE from 'three/webgpu';
import {
  Fn, If, float, vec2, vec3, vec4, uniform, texture, attribute, uv, positionGeometry, positionWorld, normalWorld, cameraPosition, instanceIndex, hash,
  mix, pow, max, min, abs, clamp, smoothstep, step, floor, fract, dot, cross, normalize, reflect, atan, asin, sin, cos, exp, mod, dFdx, dFdy, varying,
  pass, agxToneMapping, luminance, screenCoordinate, interleavedGradientNoise, frontFacing, sRGBTransferOETF, time, texture3D, sqrt,
} from 'three/tsl';
import { grade as gradeJS } from './grade.js';
import { bloom } from 'three/addons/tsl/display/BloomNode.js';

export async function run(H) {
const [E_DAY, E_DUSK] = H.exposure;                  // camera exposure of the two states, outdoors
const $ = (id) => document.getElementById(id);
const F = 0.3048;                                   // the house is described in feet, as in the drawings
const coarse = matchMedia('(pointer: coarse)').matches, still = matchMedia('(prefers-reduced-motion: reduce)').matches;

// ------------------------------------------------------------------ headset: WebXR needs the WebGL 2 backend, a lighter scene and no full-screen passes.
// Phones and tablets draw that same light scene, which leaves them enough power for the full definition of their screen.
const query = new URLSearchParams(location.search);
const xrOK = await (navigator.xr?.isSessionSupported('immersive-vr') ?? Promise.resolve(false)).catch(() => false);
const headset = /OculusBrowser|Quest|PicoBrowser|Wolvic|Mobile VR/i.test(navigator.userAgent);
const VR = xrOK && (headset || query.has('vr')), PHONE = coarse && !headset && !VR, LITE = VR || PHONE;

// ------------------------------------------------------------------ loading
const man = await (await fetch(LITE ? 'data/scene-vr.json' : 'data/scene.json')).json();
const total = man.bytes + Object.values(man.tex).reduce((a, t) => a + t.bytes, 0);
let got = 0;
async function bytes(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  const rd = r.body.getReader(), parts = [];
  for (;;) {
    const { done, value } = await rd.read();
    if (done) break;
    parts.push(value); got += value.length;
    $('bar').value = got / total; $('msg').textContent = `${H.loading}: ${(got / 1e6).toFixed(0)} of ${(total / 1e6).toFixed(0)} MB`;
  }
  return new Blob(parts);
}

const renderer = new THREE.WebGPURenderer({ canvas: $('view'), antialias: true, powerPreference: 'high-performance', forceWebGL: LITE || query.has('webgl'), multiview: VR });
renderer.toneMapping = THREE.NoToneMapping;
if (LITE) renderer.outputColorSpace = THREE.LinearSRGBColorSpace;   // the materials write display values themselves, see paint(). Before init(): otherwise the context, and with it the headset view, gets no MSAA
try { await renderer.init(); } catch (e) { $('msg').textContent = 'This browser cannot draw the 3D view: it needs WebGPU or WebGL 2.'; throw e; }
const maxTex = Math.min(renderer.backend.device?.limits.maxTextureDimension2D ?? renderer.backend.gl?.getParameter(3379) ?? 4096, PHONE ? (navigator.deviceMemory >= 6 ? 8192 : navigator.deviceMemory >= 4 ? 4096 : 3072) : 8192);

const FLAT = /^(A|B|C|S|ground)_/;                    // light maps
const TILE = new RegExp(`^(${H.tiles})$`);           // textures that repeat, mirrored
const T = {};
async function loadTex(name) {
  const blob = new Blob([await bytes(`data/${name}.webp`)], { type: 'image/webp' });
  const o = { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' };
  let bmp = await createImageBitmap(blob, o);
  const big = Math.max(bmp.width, bmp.height);
  if (big > maxTex) {
    const k = maxTex / big, w = Math.round(bmp.width * k), h = Math.round(bmp.height * k);
    bmp.close(); bmp = await createImageBitmap(blob, { ...o, resizeWidth: w, resizeHeight: h, resizeQuality: 'high' });
  }
  const t = new THREE.Texture(bmp);
  t.flipY = false; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = !FLAT.test(name);
  t.minFilter = t.generateMipmaps ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter;
  t.wrapS = /^env|^pano|^far/.test(name) ? THREE.RepeatWrapping : TILE.test(name) ? THREE.MirroredRepeatWrapping : THREE.ClampToEdgeWrapping;
  t.wrapT = TILE.test(name) ? THREE.MirroredRepeatWrapping : THREE.ClampToEdgeWrapping;
  if (name === 'slab') t.wrapS = t.wrapT = THREE.RepeatWrapping;
  if (LITE && FLAT.test(name)) {         // light maps: only a few smaller levels, so that thin lines do not flicker far away and islands do not mix
    t.mipmaps = [bmp]; for (let i = 1; i < 4; i++) t.mipmaps.push(await createImageBitmap(bmp, { resizeWidth: bmp.width >> i, resizeHeight: bmp.height >> i, resizeQuality: 'medium', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }));
    t.minFilter = THREE.LinearMipmapLinearFilter;
  }
  t.anisotropy = LITE ? (+query.get('an') || 4) : 8; t.needsUpdate = true;
  T[name] = t;
}
const unbase = (s) => Uint8Array.fromBase64?.(s) ?? Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
const unzip = async (b) => new Response(new Blob([unbase(JSON.parse(await b.text()))]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
let bin;
try { [bin] = await Promise.all([bytes(LITE ? 'data/geometry-vr.json' : 'data/geometry.json').then(unzip), ...Object.keys(man.tex).map(loadTex)]); } catch (e) { $('msg').textContent = 'The scene did not load completely. Reload the page to try again.'; throw e; }
const arr = (C, [o, n]) => new C(bin, o, n);

// ------------------------------------------------------------------ light helpers (textures store (value / scale) ^ 1/2.2)
const uEye = uniform(new THREE.Vector3()), uDusk = uniform(0), uAdapt = uniform(1), uWind = uniform(still ? 0 : 1);
// headset: x ^ 2.2 as a polynomial (within a few %), far cheaper than pow
const dec = (c, s) => LITE ? Fn(() => { const x = vec3(c.rgb).toVar(); return x.mul(x).mul(x.mul(x.mul(-0.5176).add(0.9533)).add(0.5327)).mul(s); })() : pow(c.rgb, vec3(2.2)).mul(s);
const both = (a, b) => mix(a.mul(E_DAY), b.mul(E_DUSK), uDusk);
const S = (n) => man.tex[n].scale;
// headset: only read the state that is shown, both only while the light changes. Shared values are stored before the branches.
const raw = (n, t) => man.tex[n].sq ? vec4(t.rgb.mul(t.rgb), 1) : t;       // light maps with finer dark tones are stored as a square root
const two = (n, c, read) => LITE ? Fn(() => {
  const q = vec2(c).toVar(), o = vec3(0).toVar();
  If(uDusk.lessThan(.997), () => { o.addAssign(dec(raw(n + '_day', read(T[n + '_day'], q)), S(n + '_day')).mul(E_DAY).mul(uDusk.oneMinus())); });
  If(uDusk.greaterThan(.003), () => { o.addAssign(dec(raw(n + '_dusk', read(T[n + '_dusk'], q)), S(n + '_dusk')).mul(E_DUSK).mul(uDusk)); });
  return o;
})() : both(dec(raw(n + '_day', read(T[n + '_day'], c)), S(n + '_day')), dec(raw(n + '_dusk', read(T[n + '_dusk'], c)), S(n + '_dusk')));
const lit = (n, c) => two(n, c, (t, q) => texture(t, q));
const litLod = (n, c, l) => two(n, c, (t, q) => texture(t, q).level(l));
const dirUV = (d) => vec2(atan(d.x, d.z.negate()).div(Math.PI * 2).add(.5), asin(clamp(d.y, -1, 1)).div(Math.PI).add(.5));
const IN0 = vec3(H.room.x[0] * F, H.room.z[0] * F, -H.room.y[1] * F), IN1 = vec3(H.room.x[1] * F, H.room.z[1] * F, -H.room.y[0] * F), INC = vec3(H.room.eye[0] * F, H.room.eye[2] * F, -H.room.eye[1] * F);   // the main room, a box
const insideAt = (p) => step(IN0.x.add(.02), p.x).mul(step(p.x, IN1.x)).mul(step(IN0.z, p.z)).mul(step(p.z, IN1.z)).mul(step(IN0.y.sub(.01), p.y)).mul(step(p.y, IN1.y));
const hallAt = !H.halls ? null : (p) => H.halls.map(([a, b, c, d, e, f]) => step(a * F, p.x).mul(step(p.x, b * F)).mul(step(-d * F, p.z)).mul(step(p.z, -c * F)).mul(step(e * F - .01, p.y)).mul(step(p.y, f * F))).reduce((m, v) => max(m, v));   // other rooms: reflect the same indoor picture, not the sky
// reflections: outdoor panorama, or the room seen from its centre and re-projected on its walls
const roomRefl = (p, r, l) => {
  const a = IN0.sub(p).div(r), b = IN1.sub(p).div(r), m = max(a, b);
  return litLod('envin', dirUV(normalize(p.add(r.mul(min(m.x, min(m.y, m.z)))).sub(INC))), l);
};
const refl = (p, r, l) => LITE ? Fn(() => {
  const P = vec3(p).toVar(), D = vec3(r).toVar(), o = vec3(0).toVar();
  If(insideAt(P).greaterThan(.5), () => { o.assign(roomRefl(P, D, l)); }).Else(() => { if (hallAt) If(hallAt(P).greaterThan(.5), () => { o.assign(litLod('envin', dirUV(D), l)); }).Else(() => { o.assign(litLod('env', dirUV(D), l)); }); else o.assign(litLod('env', dirUV(D), l)); });
  return o;
})() : mix(hallAt ? mix(litLod('env', dirUV(r), l), litLod('envin', dirUV(r), l), hallAt(p)) : litLod('env', dirUV(r), l), roomRefl(p, r, l), insideAt(p));
const lum = (c) => dot(c, vec3(.2126, .7152, .0722));
// picture: AgX like the Blender renders, a little contrast and saturation
const gradeExact = (hdr) => { const d = sRGBTransferOETF(clamp(agxToneMapping(hdr, float(1)), 0, 1)), k = mix(d, smoothstep(0, 1, d), .22); return mix(vec3(lum(k)), k, 1.06); };
// headset: the same curve read from a small colour cube, whose axes are sqrt(c / (c + .35))
const LUT_N = 48;
const lut = LITE ? (() => {
  const fine = query.has('lut16'), d = new (fine ? Uint16Array : Uint8Array)(LUT_N ** 3 * 4), axis = Array.from({ length: LUT_N }, (_, i) => { const t = Math.min(.9995, i / (LUT_N - 1)) ** 2; return .35 * t / (1 - t); });
  let o = 0;
  for (const b of axis) for (const g of axis) for (const r of axis) { for (const v of gradeJS(r, g, b)) d[o++] = fine ? THREE.DataUtils.toHalfFloat(v) : Math.round(Math.min(1, Math.max(0, v)) * 255); d[o++] = fine ? 15360 : 255; }
  const t = new THREE.Data3DTexture(d, LUT_N, LUT_N, LUT_N); t.format = THREE.RGBAFormat; t.type = fine ? THREE.HalfFloatType : THREE.UnsignedByteType; t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
})() : null;
const grade = !LITE || query.has('exact') ? gradeExact : (hdr) => Fn(() => { const c = max(vec3(hdr), 0).toVar(); return texture3D(lut, sqrt(c.div(c.add(.35))).mul((LUT_N - 1) / LUT_N).add(.5 / LUT_N)).level(0).rgb; })();
// colour of a material: light, graded later by the full-screen pass, or (headset) graded right here, per vertex for the small things
const paint = (c, a = 1) => vec4(LITE ? grade(c.mul(uAdapt)) : c, a);
const paintV = (c) => LITE ? vec4(varying(grade(c.mul(uAdapt))), 1) : vec4(varying(c), 1);
const groundUV = (p) => vec2(p.x.sub(man.centre[0]).add(man.near), p.z.negate().sub(man.centre[1]).add(man.near)).div(man.near * 2);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(44, 1, .05, 200);
camera.rotation.order = 'YXZ';

// ------------------------------------------------------------------ house
const tuv = attribute('tuv', 'vec2'), luv = attribute('luv', 'vec2');
const KIT = { THREE, F, LITE, PHONE, VR, still, man, arr, T, S, dec, lit, litLod, both, two, refl, dirUV, lum, paint, paintV, grade, groundUV, uEye, uDusk, uAdapt, uWind, scene, camera, tuv, luv };
const wood = (n, w, h) => dec(texture(T[n], tuv.div(vec2(w, h))), S(n));
const flat = (r, g, b) => vec3(r, g, b);
Object.assign(KIT, { wood, flat });
// colour, specular at normal incidence, blur of the reflection, own light, share of the reflection kept
const MATS = H.materials(KIT);
function houseMaterial(name, group) {
  const m = new THREE.MeshBasicNodeMaterial({ side: H.twoSided?.includes(name) ? THREE.DoubleSide : THREE.FrontSide });
  m.name = name;
  const [albedo, f0, blur, glow, shine = 1] = MATS[name](group);
  const light = group === 'metal' ? both(vec3(1.1), vec3(.11)) : lit(group, luv);
  let c = albedo.mul(light);
  if (f0) {
    const v = normalize(positionWorld.sub(cameraPosition)), n = normalize(normalWorld), nv = clamp(dot(n, v).negate(), 0, 1);
    const fr = float(f0).add(pow(float(1).sub(nv), 5).mul((f0 > .3 ? 1 : .55) - f0));
    const occ = group === 'metal' || H.metals?.includes(name) ? float(1) : smoothstep(0, f0 > .3 ? .12 : .32, lum(light));
    c = c.add(refl(positionWorld, reflect(v, n), blur).mul(fr).mul(occ).mul(shine));
  }
  if (glow) c = c.add(glow);
  m.colorNode = paint(c);
  return m;
}
const glassMat = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide });
{
  const v = normalize(positionWorld.sub(cameraPosition)), n = normalize(normalWorld);
  const fr = clamp(pow(float(1).sub(abs(dot(n, v))), 5).mul(.88).add(.08), 0, 1), a = float(1).sub(float(1).sub(fr).mul(.955));
  const r = reflect(v, n), camIn = insideAt(cameraPosition);
  const R = mix(hallAt ? mix(litLod('env', dirUV(r), 0), litLod('envin', dirUV(r), 0), hallAt(cameraPosition)) : litLod('env', dirUV(r), 0), roomRefl(positionWorld.add(r.mul(.02)), r, 0), camIn);
  glassMat.colorNode = paint(R.mul(fr).div(a), a);
}
for (const m of man.mesh) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(arr(Float32Array, m.pos), 3));
  g.setAttribute('normal', new THREE.BufferAttribute(arr(Int8Array, m.nor), 4, true));
  g.setAttribute('luv', new THREE.BufferAttribute(arr(Uint16Array, m.luv), 2, true));
  g.setAttribute('tuv', new THREE.BufferAttribute(arr(Float32Array, m.tuv), 2));
  g.setIndex(new THREE.BufferAttribute(arr(Uint32Array, m.idx), 1));
  const o = new THREE.Mesh(g, m.group === 'glass' ? glassMat : houseMaterial(m.mat, m.group));
  if (m.group === 'glass') o.renderOrder = 5;
  o.matrixAutoUpdate = false; scene.add(o);
}

// ------------------------------------------------------------------ ground, distant woods and sky
const [CX, CY] = man.centre, RN = man.near;
const groundH = man.height ? (() => {              // feet: from the heights stored with the scene, or the function of the house
  const { n, lo, hi, z } = man.height, h = arr(Uint16Array, z), at = (i, j) => h[j * n + i], cl = (v) => Math.min(n - 1.001, Math.max(0, v));
  return (x, y) => { const u = cl((x * F - CX + RN) / (2 * RN) * (n - 1)), v = cl((y * F - CY + RN) / (2 * RN) * (n - 1)), i = u | 0, j = v | 0, a = u - i, b = v - j; return (lo + (hi - lo) * ((at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b) / 65535) / F; };
})() : H.groundH;
const heightTex = (() => {                         // the same heights for the grass, as a texture
  const n = 256, d = new Float32Array(n * n * 4);
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) d[(j * n + i) * 4] = groundH((CX - RN + 2 * RN * (i + .5) / n) / F, (CY - RN + 2 * RN * (j + .5) / n) / F) * F;
  const h = new Uint16Array(d.length); for (let i = 0; i < d.length; i++) h[i] = THREE.DataUtils.toHalfFloat(d[i]);
  const t = new THREE.DataTexture(h, n, n, THREE.RGBAFormat, THREE.HalfFloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
})();
{
  const n = man.height ? (man.height.n - 1) / (LITE ? 2 : 1) : LITE ? 80 : 160, g = new THREE.PlaneGeometry(2 * RN, 2 * RN, n, n).rotateX(-Math.PI / 2).translate(CX, 0, -CY), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) p.setY(i, groundH(p.getX(i) / F, -p.getZ(i) / F) * F);
  if (H.ground) g.computeVertexNormals();
  if (LITE && man.height?.idx) g.setIndex(new THREE.BufferAttribute(arr(Uint32Array, man.height.idx), 1));   // same picture, triangles only where the ground bends
  const m = new THREE.MeshBasicNodeMaterial(), c = groundUV(positionWorld);
  KIT.groundH = groundH; KIT.heightTex = heightTex;
  const soil = dec(texture(T.albedo, c), S('albedo')).mul(lit('ground', c)); m.colorNode = paint(H.ground ? H.ground(KIT, soil) : soil);
  const lawn = new THREE.Mesh(g, m); lawn.renderOrder = LITE ? 4.4 : 0; scene.add(lawn);   // headset: drawn after what hides it
  // dome around the near zone: the panorama starts at a given share of its full height. A house with a distant view gives its top too: a picture with holes, in front of what the house draws at infinity
  const A = LITE ? 72 : 128, NV = LITE ? 24 : 48, R = RN - .4, e0 = (H.horizon - .5) * Math.PI, e1 = ((H.horizonTop ?? 1) - .5) * Math.PI, pos = [], u = [], ix = [];
  for (let j = 0; j <= NV; j++) for (let i = 0; i <= A; i++) {
    const e = e0 + (e1 - e0) * j / NV, a = (i / A - .5) * Math.PI * 2;
    pos.push(CX + R * Math.cos(e) * Math.sin(a), 2.6 + R * Math.sin(e), -CY - R * Math.cos(e) * Math.cos(a)); u.push(i / A, j / NV);
    if (i < A && j < NV) { const k = j * (A + 1) + i; ix.push(k, k + 1, k + A + 1, k + 1, k + A + 2, k + A + 1); }
  }
  const s = new THREE.BufferGeometry(); s.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); s.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2)); s.setIndex(ix);
  const sm = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide }); sm.colorNode = paint(lit('pano', uv()), H.horizonTop ? texture(T.pano_day, uv()).a : 1); if (H.horizonTop) { sm.transparent = true; sm.depthWrite = false; }
  const dome = new THREE.Mesh(s, sm); dome.renderOrder = H.horizonTop ? 4.6 : LITE ? 4.5 : 0; scene.add(dome);
}

// ------------------------------------------------------------------ trees: every leaf is an instance with its own baked light
const LO = vec3(...man.box[0]), SPAN = vec3(...man.box[1].map((v, i) => v - man.box[0][i]));
const rot = (q, v) => { const t = cross(q.xyz, v).mul(2); return v.add(t.mul(q.w)).add(cross(q.xyz, t)); };
const MAPLE = [[0, 0, 0], [.16, .10, .02], [.50, .16, -.06], [.27, .36, .03], [.44, .66, -.05], [.14, .60, .03], [0, 1, -.09], [-.14, .60, .03], [-.44, .66, -.05], [-.27, .36, .03], [-.50, .16, -.06], [-.16, .10, .02], [0, .36, .05]];
const OVAL = [[0, 0, 0], [.27, .42, -.05], [0, 1, -.10], [-.27, .42, -.05], [0, .45, .05]];
function leafGeometry(v) {
  const g = new THREE.InstancedBufferGeometry(), n = v.length - 1, ix = [];
  for (let k = 0; k < n; k++) ix.push(n, k, (k + 1) % n);
  g.setAttribute('position', new THREE.Float32BufferAttribute(v.flat(), 3)); g.setIndex(ix);
  return g;
}
// headset: simpler outlines
const MAPLE6 = [[0, .02, 0], [.50, .20, -.05], [.38, .64, -.03], [0, 1, -.09], [-.38, .64, -.03], [-.50, .20, -.05]], OVAL4 = [[0, 0, 0], [.27, .45, -.05], [0, 1, -.10], [-.27, .45, -.05]];
const mapleLite = () => { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(MAPLE6.flat(), 3)); g.setIndex([0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 5]); return g; };
const isOval = (k) => (man.oval ?? ['oval']).includes(k);
const foliage = [], cells = [], lawns = [];
const cellGrow = uniform(1).onObjectUpdate(({ object }) => object.userData.grow);
function leafMaterial(k, grow) {
  const m = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide });
  const ip = attribute('ip', 'vec4'), q = normalize(attribute('iq', 'vec4')), p0 = ip.xyz.mul(SPAN).add(LO), rnd = attribute('ca', 'vec4').w;
  let p = p0.add(rot(q, positionGeometry.mul(ip.w.mul(.6).mul(grow))));
  if (k !== 'litter') {                             // breeze: slow sway of the branches, quick flutter of the leaf
    const amp = smoothstep(1.5, 12, p0.y).mul(uWind).mul(LITE ? float(1).sub(smoothstep(9, 20, p0.sub(uEye).length())) : 1), t = time;
    const sway = vec3(sin(t.mul(.9).add(p0.x.mul(.35)).add(p0.z.mul(.2))), 0, cos(t.mul(.7).add(p0.z.mul(.4)))).mul(.035);
    p = p.add(sway.mul(amp)).add(vec3(sin(t.mul(3.1).add(rnd.mul(40))), cos(t.mul(2.7).add(rnd.mul(60))), sin(t.mul(3.7).add(rnd.mul(25)))).mul(positionGeometry.y).mul(.012).mul(amp));
  }
  m.positionNode = p;
  const [sa, sb] = man.treeScale.leaf;
  m.colorNode = paintV(both(dec(attribute('ca', 'vec4'), sa), dec(attribute('cb', 'vec4'), sb)).mul(rnd.mul(.3).add(.88)));
  return m;
}
// headset: every leaf is written out as plain triangles with its final colours, so that the graphics chip has next to nothing to compute.
// A vertex is the foot of the leaf plus an offset, so that a cell can still grow its leaves when it shows fewer of them.
const KEEP = .85, REACH = .7;
function leafSoup(c, shape) {
  const n = Math.ceil(c.n * KEEP), nv = shape.length, P = arr(Uint16Array, c.pos), Q = arr(Int8Array, c.quat), A = arr(Uint8Array, c.day), B = arr(Uint8Array, c.dusk);
  const foot = new Uint16Array(n * nv * 4), off = new Int8Array(n * nv * 4), ca = new Uint8Array(n * nv * 4), cb = new Uint8Array(n * nv * 4);
  for (let i = 0, o = 0; i < n; i++) {
    const j = i * 4; let x = Q[j], y = Q[j + 1], z = Q[j + 2], w = Q[j + 3]; const l = Math.hypot(x, y, z, w) || 1; x /= l; y /= l; z /= l; w /= l;
    const s = P[j + 3] / 65535 * .6 / REACH * 127;
    for (let v = 0; v < nv; v++, o += 4) {
      const [a, b, d] = shape[v], tx = 2 * (y * d - z * b), ty = 2 * (z * a - x * d), tz = 2 * (x * b - y * a);
      foot[o] = P[j]; foot[o + 1] = P[j + 1]; foot[o + 2] = P[j + 2]; foot[o + 3] = v ? 65535 : 0;
      off[o] = Math.round((a + w * tx + y * tz - z * ty) * s); off[o + 1] = Math.round((b + w * ty + z * tx - x * tz) * s); off[o + 2] = Math.round((d + w * tz + x * ty - y * tx) * s);
      for (let q = 0; q < 3; q++) { ca[o + q] = A[j + q]; cb[o + q] = B[j + q]; } ca[o + 3] = A[j + 3];
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(foot, 4, true)); g.setAttribute('off', new THREE.BufferAttribute(off, 4, true)); g.setAttribute('ca', new THREE.BufferAttribute(ca, 4, true)); g.setAttribute('cb', new THREE.BufferAttribute(cb, 4, true));
  return g;
}
const soupIndex = (nv, tri, n) => { const a = new Uint32Array(n * tri.length); for (let i = 0, o = 0; i < n; i++) for (const t of tri) a[o++] = i * nv + t; return new THREE.BufferAttribute(a, 1); };
function soupMaterial(wind) {
  const m = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide }), ip = attribute('position', 'vec4'), rnd = attribute('ca', 'vec4').w, p0 = ip.xyz.mul(SPAN).add(LO);
  let p = p0.add(attribute('off', 'vec4').xyz.mul(cellGrow.mul(REACH)));
  if (wind) {
    const amp = smoothstep(1.5, 12, p0.y).mul(uWind).mul(float(1).sub(smoothstep(8, 15, p0.sub(uEye).length()))), t = time;
    p = p.add(vec3(sin(t.mul(.9).add(p0.x.mul(.35)).add(p0.z.mul(.2))), 0, cos(t.mul(.7).add(p0.z.mul(.4)))).mul(.035).mul(amp)).add(vec3(sin(t.mul(3.1).add(rnd.mul(40))), cos(t.mul(2.7).add(rnd.mul(60))), sin(t.mul(3.7).add(rnd.mul(25)))).mul(ip.w).mul(.010).mul(amp));
  }
  m.positionNode = p;
  m.colorNode = vec4(varying(mix(attribute('ca', 'vec4').xyz, attribute('cb', 'vec4').xyz, uDusk).mul(sqrt(uAdapt))), 1);
  return m;
}
function leaves(g, b, m) {
  g.setAttribute('ip', new THREE.InstancedBufferAttribute(arr(Uint16Array, b.pos), 4, true));
  g.setAttribute('iq', new THREE.InstancedBufferAttribute(arr(Int8Array, b.quat), 4, true));
  g.setAttribute('ca', new THREE.InstancedBufferAttribute(arr(Uint8Array, b.day), 4, true));
  g.setAttribute('cb', new THREE.InstancedBufferAttribute(arr(Uint8Array, b.dusk), 4, true));
  g.instanceCount = b.n;
  const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.matrixAutoUpdate = false; scene.add(o);
  return o;
}
const bound = (o, [x, y, z, r]) => { o.geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(x, y, z), r); o.frustumCulled = true; };
const SOUP = LITE ? [soupMaterial(true), soupMaterial(false)] : null;
for (const [k, b] of Object.entries(man.leaf)) {
  if (!LITE) { const grow = uniform(1), o = leaves(leafGeometry(isOval(k) ? OVAL : MAPLE), b, leafMaterial(k, grow)); foliage.push({ g: o.geometry, n: b.n, grow, k }); continue; }
  const maple = !isOval(k), shape = maple ? MAPLE6 : OVAL4, most = Math.ceil(Math.max(...b.map((c) => c.n)) * KEEP);
  const full = maple ? soupIndex(6, [0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 5], most) : soupIndex(4, [0, 1, 2, 0, 2, 3], most), kite = maple ? soupIndex(6, [0, 1, 3, 0, 3, 5], most) : full, one = soupIndex(maple ? 6 : 4, maple ? [0, 2, 4] : [0, 1, 2], most);
  for (const c of b) {
    const g = leafSoup(c, shape); g.setIndex(full);
    const o = new THREE.Mesh(g, SOUP[0]); o.matrixAutoUpdate = false; o.userData.grow = 1; bound(o, c.sphere); scene.add(o);
    cells.push({ o, k, n: Math.ceil(c.n * KEEP), c: c.sphere, lod: [[full, maple ? 12 : 6, 1.14], [kite, 6, 1.14], [one, 3, maple ? 1.4 : 1.5]] });
  }
}
{
  const b = man.wood, g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(arr(Uint16Array, b.pos), 4, true));
  g.setAttribute('normal', new THREE.BufferAttribute(arr(Int8Array, b.nor), 4, true));
  g.setAttribute('ca', new THREE.BufferAttribute(arr(Uint8Array, b.day), 4, true));
  g.setAttribute('cb', new THREE.BufferAttribute(arr(Uint8Array, b.dusk), 4, true));
  g.setIndex(new THREE.BufferAttribute(arr(Uint32Array, b.idx), 1));
  const m = new THREE.MeshBasicNodeMaterial(), [sa, sb] = man.treeScale.wood;
  m.positionNode = attribute('position', 'vec4').xyz.mul(SPAN).add(LO);
  const w = positionWorld, n = abs(normalWorld), k = smoothstep(-.25, .25, n.x.sub(n.z));
  const bk = mix(texture(T.bark, vec2(w.x.div(1.6), w.y.div(3.2))), texture(T.bark, vec2(w.z.div(1.6), w.y.div(3.2))), k);
  m.colorNode = paint(dec(bk, S('bark')).mul(vec3(.088, .077, .063)).mul(varying(both(dec(attribute('ca', 'vec4'), sa), dec(attribute('cb', 'vec4'), sb)))));
  if (!LITE) { const o = new THREE.Mesh(g, m); o.frustumCulled = false; scene.add(o); }
  else for (const c of b.chunks) {
    const h = new THREE.BufferGeometry(); for (const n in g.attributes) h.setAttribute(n, g.attributes[n]); h.setIndex(g.index); h.setDrawRange(c.start, c.limb + c.twig);
    const o = new THREE.Mesh(h, m); o.matrixAutoUpdate = false; bound(o, c.sphere); scene.add(o); cells.push({ o, k: 'wood', w: c, c: c.sphere });
  }
}
// headset: each cell shows fewer, larger leaves and fewer twigs with distance; near cells are drawn first
const LOD = PHONE ? [14, 30] : H.leafLod ?? [5, 13];           // metres; a phone draws one picture, not two
let leafK = 1, lawnK = 1, thinned = [1e9, 0, 0, 0];
function thin(x, y, z) {
  if (Math.hypot(x - thinned[0], z - thinned[2]) < 1.2 && Math.abs(y - thinned[1]) < .8 && thinned[3] === leafK + lawnK) return;   // never while only the head moves
  thinned = [x, y, z, leafK + lawnK];
  lawns.forEach((f, i) => { f.g.instanceCount = Math.round(f.n * lawnK * (H.lawnShare?.(i, y / F) ?? 1)); });
  const share = H.leafShare?.(x / F, -z / F, y / F) ?? 1; H.near?.(x, y, z);
  for (const e of cells) {
    const d = Math.max(0, Math.hypot(e.c[0] - x, e.c[1] - y, e.c[2] - z) - e.c[3] * .6);
    e.o.renderOrder = 1 + Math.min(3, d / 40);
    const f = Math.min(KEEP, Math.max(H.leafMin ?? .16, 9 / (d + 1))) * leafK * share;
    if (e.w) { if (d > 15 * share ** 2) e.o.geometry.setDrawRange(...e.w.far); else e.o.geometry.setDrawRange(e.w.start, e.w.limb + Math.floor(e.w.twig / 3 * f * .75) * 3); }
    else {
      const litter = e.k === 'litter', t = litter ? 1 : d < LOD[0] ? 0 : d < LOD[1] ? 1 : 2, [ix, n, grow] = e.lod[t], g = e.o.geometry;   // whole leaf, two triangles, one triangle
      if (g.index !== ix) g.setIndex(ix);
      e.o.material = SOUP[t < 2 && !litter ? 0 : 1]; g.setDrawRange(0, Math.ceil(e.n * (litter ? 1 : f / KEEP)) * n); e.o.userData.grow = litter ? 1.4 : grow * f ** -.36 * (H.leafSize ?? 1);
    }
  }
}

// ------------------------------------------------------------------ what only this house has around it
Object.assign(KIT, { lawns, cells, rot, MAPLE, OVAL, leafGeometry, mapleLite, bound });
H.scenery?.(KIT);

// marker shown where a click sends the visitor
const ring = new THREE.Mesh(new THREE.RingGeometry(.17, .2, 48).rotateX(-Math.PI / 2), new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false }));
ring.material.colorNode = LITE ? vec4(1, 1, 1, .85) : vec4(2, 2, 2, .8); ring.visible = false; ring.renderOrder = 6; scene.add(ring);

// ------------------------------------------------------------------ picture: slight glow, grading, dithering
let draw = () => renderer.render(scene, camera);
if (!LITE) {
  const pipeline = new THREE.RenderPipeline(renderer), col = pass(scene, camera).getTextureNode();
  const glow = bloom(col.mul(uAdapt), H.glow ?? .12, .5, 1.6);
  pipeline.outputColorTransform = false;
  pipeline.outputNode = vec4(grade(col.rgb.mul(uAdapt).add(glow.rgb)).add(interleavedGradientNoise(screenCoordinate.xy).sub(.5).div(255)), 1);
  draw = () => pipeline.render();
}

// ------------------------------------------------------------------ walking
const eye = 5.4 * F;
const me = { x: 0, z: 0, h: 0, yaw: 0, pitch: 0, y: 0 }, vel = { x: 0, z: 0 }, keys = new Set(), stick = { x: 0, y: 0 };
let goal = null, way = [], fov = 44;
const { surface, free, pick: hit, blocked, route } = H.walk(KIT), VIEWS = H.views;
function head(g) {                                 // walk to g, around what stands in between
  way = route ? route({ x: me.x, z: me.z, h: me.h }, { x: g.x, z: g.z, h: g.y / F }) : [g]; goal = way[way.length - 1]; stuck = 0;
  ring.position.set(goal.x, (goal.h === undefined ? g.y : goal.h * F) + .02, goal.z); ring.visible = true;
}
function pick(cx, cy) {                            // first walkable surface under the pointer
  const r = $('view').getBoundingClientRect(), rc = new THREE.Raycaster();
  rc.setFromCamera(new THREE.Vector2((cx - r.left) / r.width * 2 - 1, 1 - (cy - r.top) / r.height * 2), camera);
  return hit(rc.ray.origin, rc.ray.direction);
}
function go(i, now) {
  const [, [x, y], [ax, ay], p, z] = VIEWS[i];
  const put = () => {
    const h = surface(x, y, z); Object.assign(me, { x: x * F, z: -y * F, h: Number.isNaN(h) ? z : h, yaw: Math.atan2(-(ax - x), ay - y), pitch: p }); me.y = me.h * F; goal = null; ring.visible = false; adapt(1);
    [...$('views').children].forEach((b, k) => b.setAttribute('aria-pressed', k === i));
  };
  if (now || still) return put();
  $('veil').style.opacity = 1; setTimeout(() => { put(); $('veil').style.opacity = 0; }, 230);
}
$('views').innerHTML = VIEWS.map(([n], i) => `<button data-i="${i}" aria-pressed="false">${n}</button>`).join('');
$('views').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) go(+b.dataset.i); });
const moved = () => { for (const b of $('views').children) b.setAttribute('aria-pressed', false); $('hint').style.opacity = 0; };
const cv = $('view'), ptr = new Map();
let drag = 0, pinch = 0;
cv.addEventListener('pointerdown', (e) => { cv.setPointerCapture(e.pointerId); ptr.set(e.pointerId, [e.clientX, e.clientY]); drag = ptr.size > 1 ? 99 : 0; pinch = 0; });
cv.addEventListener('pointermove', (e) => {
  const o = ptr.get(e.pointerId); if (!o) return;
  const dx = e.clientX - o[0], dy = e.clientY - o[1]; ptr.set(e.pointerId, [e.clientX, e.clientY]);
  if (ptr.size === 2) { const [a, b] = [...ptr.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch) fov = Math.min(70, Math.max(22, fov * pinch / d)); pinch = d; return; }
  drag += Math.abs(dx) + Math.abs(dy);
  const k = camera.fov * Math.PI / 180 / cv.clientHeight; me.yaw += dx * k; me.pitch = Math.min(1.3, Math.max(-1.3, me.pitch + dy * k));
});
const up = (e) => {
  if (ptr.delete(e.pointerId) && e.type === 'pointerup' && drag < 6) { const g = pick(e.clientX, e.clientY); if (g) { head(g); moved(); } }
};
cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
cv.addEventListener('wheel', (e) => { e.preventDefault(); fov = Math.min(70, Math.max(22, fov * Math.exp(e.deltaY * .0008))); }, { passive: false });
const MOVE = { KeyW: [0, 1], ArrowUp: [0, 1], KeyS: [0, -1], ArrowDown: [0, -1], KeyA: [-1, 0], KeyD: [1, 0], ArrowLeft: 'l', ArrowRight: 'r' };
addEventListener('keydown', (e) => { if (MOVE[e.code] && !e.target.closest?.('input,a')) { keys.add(e.code); goal = null; ring.visible = false; moved(); e.preventDefault(); } if (e.key === 'Escape') about(false); });
addEventListener('keyup', (e) => keys.delete(e.code)); addEventListener('blur', () => keys.clear());
const about = (v) => { $('info').hidden = !v; $('about').setAttribute('aria-expanded', v); };
$('about').addEventListener('click', () => about($('info').hidden));
let dusk = 0; $('dusk').addEventListener('input', () => { dusk = $('dusk').value / 100; });

let stuck = 0, ad = 1;
function adapt(k) {                                // the eye opens in the house by day, closes in the lit house at dusk
  const t = H.eye(me.x / F, -me.z / F, me.h, dusk);
  ad += (t - ad) * k; uAdapt.value = ad;
}
function walk(dt) {
  let sx = stick.x, sy = stick.y, turn = 0;
  for (const k of keys) { const m = MOVE[k]; if (m === 'l') turn++; else if (m === 'r') turn--; else { sx += m[0]; sy += m[1]; } }
  me.yaw += turn * dt * 1.5;
  let wx = -Math.sin(me.yaw) * sy + Math.cos(me.yaw) * sx, wz = -Math.cos(me.yaw) * sy - Math.sin(me.yaw) * sx, l = Math.hypot(wx, wz), sp = 1.9 * (keys.size ? 1 : Math.min(1, l));
  if (goal) {
    while (way.length > 1 && Math.hypot(way[0].x - me.x, way[0].z - me.z) < .1) way.shift();
    let far = 0; for (let i = 1; i < way.length; i++) far += Math.hypot(way[i].x - way[i - 1].x, way[i].z - way[i - 1].z);
    wx = way[0].x - me.x; wz = way[0].z - me.z; l = Math.hypot(wx, wz); sp = Math.min(way.length > 1 ? .9 + l * 3 : 9, 3.2, .5 + (l + far) * 1.6);      // slower before a turn
    if ((l < .06 && way.length < 2) || stuck > .5) { goal = null; ring.visible = false; l = 0; }
  }
  const tx = l ? wx / l * sp : 0, tz = l ? wz / l * sp : 0, a = 1 - Math.exp(-dt * 9);
  vel.x += (tx - vel.x) * a; vel.z += (tz - vel.z) * a;
  const ox = me.x, oz = me.z, st = (nx, nz) => { if (free(nx / F, -nz / F, me.h)) { me.x = nx; me.z = nz; me.h = surface(nx / F, -nz / F, me.h); return true; } return false; };
  const n = Math.max(1, Math.ceil(Math.hypot(vel.x, vel.z) * dt / .06));
  for (let i = 0; i < n; i++) { const dx = vel.x * dt / n, dz = vel.z * dt / n; if (!st(me.x + dx, me.z + dz)) { st(me.x + dx, me.z); st(me.x, me.z + dz); } }
  if (goal) stuck = Math.hypot(me.x - ox, me.z - oz) < .25 * sp * dt ? stuck + dt : 0;
  me.y += (me.h * F - me.y) * (1 - Math.exp(-dt * 10));
}

// ------------------------------------------------------------------ quality: fewer pixels, leaves and blades when the device cannot keep up
const Q = PHONE ? [[3, 1, 1], [2.5, 1, 1], [2, 1, 1], [1.7, .85, .75], [1.45, .7, .55], [1.25, .5, .4]] : [[2, 1, 1], [1.5, 1, 1], [1.25, .8, .8], [1, .65, .6], [.8, .5, .4], [.65, .35, .2]];
let q = PHONE ? 1 : 0, calm = 0, settle = 1500, upAt = 0, wait = 15000, vain = 0, before = 0, fixed = false;
const times = [];
function density(lf, gr) {
  leafK = lf; lawnK = gr;
  for (const f of foliage) { f.g.instanceCount = Math.round(f.n * lf); f.grow.value = lf ** -.42; }
  for (const f of lawns) f.g.instanceCount = Math.round(f.n * gr);
}
function quality(i) {
  q = i; const [pr, lf, gr] = Q[i];
  renderer.setPixelRatio(Math.min(devicePixelRatio, pr));
  density(lf, gr); resize();
}
function resize() {
  const w = cv.parentElement.clientWidth, h = cv.parentElement.clientHeight;
  if (!w || !h) return;
  renderer.setSize(w, h, false); camera.aspect = w / h;
}
const ro = new ResizeObserver(resize); ro.observe(cv.parentElement);

const light = (dt) => { adapt(1 - Math.exp(-dt * 2.5)); const d = dusk - uDusk.value; uDusk.value = Math.abs(d) < .002 ? dusk : uDusk.value + d * (still ? 1 : 1 - Math.exp(-dt * 6)); };
const setDusk = (v) => { dusk = v; $('dusk').value = v * 100; };
let vr = null;
if (VR) vr = (await import('./vr.js')).setup({ renderer, scene, camera, me, stick, walk, light, thin, density, go, free, surface, blocked, title: H.title, VIEWS, F, uEye, setDusk, getDusk: () => dusk });
if (xrOK && !PHONE) {
  $('vr').hidden = false;
  $('vr').addEventListener('click', () => { if (vr) vr.enter(); else { query.set('vr', ''); location.search = query; } });
}

let last = 0;
function step_(dt) {
  walk(dt); light(dt);
  const f = camera.aspect < 1 ? Math.min(78, fov * 1.45) : fov;
  if (camera.fov !== f) camera.fov = f;
  camera.position.set(me.x, me.y + eye, me.z); camera.rotation.set(me.pitch, me.yaw, 0); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
  uEye.value.copy(camera.position);
  if (LITE) thin(me.x, me.y + eye, me.z);
}
function frame(now) {
  now ??= performance.now(); const ms = Math.max(0, now - last); last = now;
  if (vr?.on) { vr.frame(Math.min(.05, ms / 1000)); draw(); return; }
  step_(Math.min(.05, ms / 1000));
  draw();
  if (ms < 200 && !document.hidden && !window.tour.pin && !fixed) govern(ms, now);
}
function govern(ms, now) {                         // the median ignores the hitches of loading and of a change of level
  if ((settle -= ms) > 0) return;
  if (times.push(ms) < 40) return;
  const m = times.sort((a, b) => a - b)[20]; times.length = 0;
  if (PHONE && before) {                           // a screen held at 30 Hz (battery saver) gains nothing from a softer picture: give it back
    vain = m > before * .93 ? vain + 1 : 0; before = 0;
    if (vain > 1) { fixed = true; quality(Math.max(1, q - 2)); return; }
  }
  if (m > 23 && q < Q.length - 1) { calm = 0; before = m; upAt = now + wait; wait = Math.min(240000, wait * 2); settle = 400; quality(q + 1); }
  else if (m < 17.5 && q > 0 && now > upAt) { if (++calm > 5) { calm = 0; settle = 400; quality(q - 1); } }
  else calm = 0;
}
window.tour = { vr, cells, lawns, me, go, step: step_, camera, renderer, quality, set dusk(v) { dusk = v; uDusk.value = v; $('dusk').value = v * 100; adapt(1); }, get q() { return q; }, pin: false, free, surface, scene, setGoal(x, y, z = 0) { head({ x: x * F, z: -y * F, y: z * F }); }, get way() { return goal ? way : null; }, pick };
const start = (s) => {
  quality(q); go(0, true);
  if (s?.me) { Object.assign(me, s.me); dusk = s.dusk; uDusk.value = dusk; $('dusk').value = dusk * 100; adapt(1); }
  step_(0); draw();
  renderer.setAnimationLoop(frame);
  $('load').style.opacity = 0; setTimeout(() => { $('load').hidden = true; }, still ? 0 : 700);
  if (coarse) $('how').textContent = 'Tap the ground to walk there.';
  $('hint').hidden = false; setTimeout(() => { $('hint').style.opacity = 0; }, 9000);
  window.tour.ready = true;
};
const hot = window.claude?.hot; hot?.snapshot(() => ({ me: { ...me }, dusk }));
if (hot?.ready) hot.ready(start); else start(hot?.data);
}
