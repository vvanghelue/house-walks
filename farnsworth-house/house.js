// Edith Farnsworth House: what the shared viewer needs to know about it (dimensions in feet, as in the HABS drawings).
import * as THREE from 'three/webgpu';
import {
  Fn, If, float, vec2, vec3, vec4, texture, positionGeometry, positionWorld, instanceIndex, hash, mix, max, min, abs, clamp, smoothstep, step, floor, fract, normalize, sin, cos, mod, dFdx, dFdy, time,
} from 'three/tsl';

const F = 0.3048;
const FL = 5.25, LT = 2.9167, CEIL = 14.667, L = 77.3, W = 28.667, GX = 22.02;
const TX0 = -21.98, TX1 = 33.27, TY0 = -23.354, TY1 = -0.708, SX0 = 10.64, SX1 = 22.66;
export const title = 'Farnsworth House', loading = 'Loading the house, the trees and their light', exposure = [1.27, 3.36], tiles = 'prima|teak|walnut|bark', twoSided = ['Shantung curtain'];
export const room = { x: [GX, L], y: [0, W], z: [FL, CEIL], eye: [52, 7, FL + 4.6] }, horizon = .42;

const length2 = (v) => v.length();
export function materials({ T, S, dec, LITE, wood, flat, tuv }) {
  const slabAt = (p, px, py) => {                            // 2'-9" x 2'-0" travertine slabs: 16 variants picked per slab, joints from the drawing
    const g = vec2(p.x.div(F).sub(5.635).div(2.75), p.z.negate().div(F).sub(.33).div(2.0005));
    const k2 = vec2(1 / F / 2.75, -1 / F / 2.0005), gx = px ? px.mul(k2) : dFdx(g), gy = py ? py.mul(k2) : dFdy(g);
    const id = floor(g), f = fract(g);
    const h = hash(id.x.add(id.y.mul(57)).add(1000)), h2 = hash(id.x.mul(31).add(id.y).add(4000));
    const cell = vec2(floor(h.mul(4)), floor(h2.mul(4)));
    const s = vec2(step(.5, fract(h.mul(9))), step(.5, fract(h2.mul(9))));
    const q = mix(f, vec2(1).sub(f), s).mul(.97).add(.015);
    const c = dec(texture(T.slab, cell.add(q).div(4)).grad(gx.div(4), gy.div(4)), 1);
    const e = min(f, vec2(1).sub(f)).mul(vec2(2.75, 2)), w = max(length2(gx), length2(gy)).mul(1.2).add(.009);
    const j = smoothstep(0, w, min(e.x, e.y)), k = float(.009).div(w);
    return c.mul(mix(float(1), j.mul(.8).add(.2), clamp(k.mul(1.6), .12, 1)));
  };
  const isTop = () => step(abs(positionWorld.y.sub(LT * F)), .004);
  return {
    'White painted steel': () => [flat(.79, .785, .765), .04, 3.2], 'White plaster': () => [flat(.80, .79, .77), 0, 0], 'Precast concrete': () => [flat(.36, .35, .33), 0, 0],
    'Travertine floor': () => [slabAt(positionWorld), .045, 2.4],
    'Travertine terrace': () => [LITE ? Fn(() => {     // one of the two textures is read, never both
      const c = vec3(0).toVar(), P = vec3(positionWorld).toVar(), q = tuv.yx.div(vec2(3.35, 2.44)).toVar(), gx = dFdx(q).toVar(), gy = dFdy(q).toVar(), dx = dFdx(P.xz).toVar(), dy = dFdy(P.xz).toVar();
      If(isTop().greaterThan(.5), () => { c.assign(slabAt(P, dx, dy)); }).Else(() => { c.assign(dec(texture(T.slab, q).grad(gx, gy), 1)); });
      return c.mul(.8);
    })() : mix(dec(texture(T.slab, tuv.yx.div(vec2(3.35, 2.44))), 1), slabAt(positionWorld), isTop()).mul(.8), .03, 4],
    'Travertine wall': () => [dec(texture(T.slab, tuv.div(vec2(3.35, 2.44))), 1), .035, 3],
    'Primavera veneer': () => [wood('prima', 1.2, 2.4), .04, 2.6], 'Teak veneer': () => [wood('teak', .9, 1.8), .04, 2.6], 'Table wood': () => [wood('walnut', .9, 1.8), .045, 1.8],
    'Cognac brown leather': () => [flat(.125, .039, .0185), .045, 3], 'Black leather': () => [flat(.018, .018, .02), .045, 3],
    'Wool rug': () => [flat(.70, .67, .61), 0, 0], 'Shantung curtain': () => [flat(.76, .72, .635), 0, 0], 'White linen': () => [flat(.76, .75, .73), 0, 0],
    'Birch log': () => [flat(.50, .44, .36), 0, 0], 'Ceramic': () => [flat(.05, .075, .07), .05, 1.5], 'Dark metal': () => [flat(.025, .025, .027), .05, 3],
    'Brushed stainless': () => [flat(.16, .16, .165), .5, 2.6], 'Polished steel': () => [flat(0, 0, 0), .78, .6], 'Tar': () => [flat(.012, .012, .012), 0, 0], 'Roof gravel': () => [flat(.3, .29, .27), 0, 0],
  };
}

export function groundH(x, y) {                           // feet; same function as in the Blender scene
  let h = .72 * Math.exp(-(((x - 16.6) / 15) ** 2) - ((y + 28) / 9) ** 2);
  const c01 = (v) => Math.min(1, Math.max(0, v)), s = c01((-y - 60) / 130), n = c01((y - 70) / 300), d = c01(Math.hypot(x - 35, y - 5) / 90 - .55);
  h += -8.5 * s * s * (3 - 2 * s) + 9 * n * n;
  return h + d * (.8 * Math.sin(x * .043 + 1.3) * Math.cos(y * .037) + .35 * Math.sin(x * .11 + y * .09)) + .05 * Math.sin(x * .7) * Math.sin(y * .6 + 1);
}

export const lawnShare = (i, y) => i !== 1 && y > FL + 3 ? .3 : 1;   // on the main floor the grass at the visitor's feet is hidden
export function scenery({ T, S, dec, LITE, still, man, scene, lawns, uEye, uWind, heightTex, groundUV, litLod, both, paintV, rot, MAPLE, leafGeometry, mapleLite }) {
  // ------------------------------------------------------------------ grass: blades wrapped around the camera, coloured by the lawn below them
  function grass(count, size, width, height, simple) {
    const g = new THREE.InstancedBufferGeometry();
    if (simple) { g.setAttribute('position', new THREE.Float32BufferAttribute([-1.1, 0, 0, 1.1, 0, 0, 0, 1, .8], 3)); g.setIndex([0, 1, 2]); }
    else { g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, -.75, .6, .3, .75, .6, .3, 0, 1, 1], 3)); g.setIndex([0, 1, 3, 0, 3, 2, 2, 3, 4]); }
    g.instanceCount = count;
    const m = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide });
    const i = instanceIndex, r = (k) => hash(i.add(k * 1000003));
    const base = vec2(r(1), r(2)).mul(size), e = uEye.xz, q = mod(base.sub(e), vec2(size)).add(e).sub(size / 2);
    const c = groundUV(vec3(q.x, 0, q.y)), alb = dec(texture(T.albedo, c).level(1.5), S('albedo'));
    const green = smoothstep(.98, 1.18, alb.g.div(alb.r.add(.001))), d = q.sub(e).length();
    const fade = float(1).sub(smoothstep(size * .36, size * .5, d)).mul(step(.02, c.x)).mul(step(c.x, .98)).mul(step(.02, c.y)).mul(step(c.y, .98));
    const h = r(3).mul(.8).add(.45).mul(height).mul(green).mul(fade), a = r(4).mul(6.283), lean = r(5).mul(.65).add(.1).mul(h).add(sin(time.mul(1.7).add(q.x.mul(1.3)).add(q.y)).mul(.08).mul(h).mul(uWind));
    const s = vec2(cos(a), sin(a)), f = vec2(sin(a).negate(), cos(a)), v = positionGeometry, wd = step(.004, h).mul(width);
    m.positionNode = vec3(q.x.add(s.x.mul(v.x).mul(wd)).add(f.x.mul(v.z).mul(lean)), texture(heightTex, c).level(0).r.add(v.y.mul(h)).sub(.004), q.y.add(s.y.mul(v.x).mul(wd)).add(f.y.mul(v.z).mul(lean)));
    const tint = mix(vec3(.42, .5, .36), vec3(1.75, 1.65, 1.35), v.y).mul(r(6).mul(.5).add(.75));
    m.colorNode = paintV(mix(alb, vec3(.12, .165, .03), .45).mul(tint).mul(litLod('ground', c, 0)));
    const o = new THREE.Mesh(g, m); o.frustumCulled = false; scene.add(o); lawns.push({ o, g, n: count });
  }
  if (LITE) { grass(17000, 6.5, .0052, .105); grass(30000, 21, .0145, .105, true); } else { grass(110000, 10, .0030, .105); grass(170000, 32, .0085, .10); }
  {                                                  // crisp fallen leaves near the visitor, where the lawn picture shows leaves
    const n = LITE ? 7000 : 26000, size = LITE ? 11 : 15, g = LITE ? mapleLite() : leafGeometry(MAPLE); g.instanceCount = n;
    const m = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide }), r = (k) => hash(instanceIndex.add(k * 1000003 + 77));
    const e = uEye.xz, q = mod(vec2(r(1), r(2)).mul(size).sub(e), vec2(size)).add(e).sub(size / 2), c = groundUV(vec3(q.x, 0, q.y));
    const alb = dec(texture(T.albedo, c).level(1), S('albedo')), dry = float(1).sub(smoothstep(.92, 1.08, alb.g.div(alb.r.add(.001))));
    const inX = step(.02, c.x).mul(step(c.x, .98)).mul(step(.02, c.y)).mul(step(c.y, .98)), fx = q.x.div(F), fy = q.y.negate().div(F);
    const box = (a, b, y0, y1) => step(a, fx).mul(step(fx, b)).mul(step(y0, fy)).mul(step(fy, y1));
    const under = max(box(0, L, 0, W), box(TX0, TX1, TY0, TY1));
    const s = dry.mul(inX).mul(float(1).sub(under)).mul(float(1).sub(smoothstep(size * .38, size * .5, q.sub(e).length()))).mul(r(3).mul(.05).add(.055));
    const a = r(4).mul(6.283), lx = positionGeometry.x, ly = positionGeometry.y.sub(.45), curl = lx.mul(lx).mul(r(5).mul(1.1).sub(.2)).add(ly.mul(ly).mul(r(6).mul(.8)));
    m.positionNode = vec3(q.x.add(lx.mul(cos(a)).sub(ly.mul(sin(a))).mul(s)), texture(heightTex, c).level(0).r.add(curl.mul(s)).add(ly.mul(r(7).sub(.5)).mul(.35).mul(s)).add(.022), q.y.add(lx.mul(sin(a)).add(ly.mul(cos(a))).mul(s)));
    const tone = mix(mix(vec3(.40, .20, .055), vec3(.50, .30, .075), r(8)), vec3(.27, .115, .04), smoothstep(.72, .8, r(9)));
    m.colorNode = paintV(tone.mul(litLod('ground', c, 0)).mul(positionGeometry.y.mul(.35).add(.72)).mul(curl.mul(.5).add(.9)));
    const o = new THREE.Mesh(g, m); o.frustumCulled = false; scene.add(o); lawns.push({ o, g, n });
  }

  // a few leaves falling from the old maple
  if (!still) {
    const g = leafGeometry(MAPLE); g.instanceCount = 46;
    const m = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide }), r = (k) => hash(instanceIndex.add(k * 7919)), t = time.mul(r(1).mul(.35).add(.55)).add(r(2).mul(60));
    const y = mod(t.negate(), 9.5), a = r(3).mul(6.283), d = r(4).mul(9).add(1.5);
    const c = vec3(float(13.4).add(cos(a).mul(d)), y, max(float(5).add(sin(a).mul(d)), .9)).add(vec3(sin(t.mul(2.1)), 0, cos(t.mul(1.7))).mul(.35));
    const q = normalize(vec4(sin(t.mul(1.9)), cos(t.mul(1.3)), sin(t.mul(2.3).add(1)), 1));
    m.positionNode = c.add(rot(q, positionGeometry.mul(.095)));
    m.colorNode = paintV(mix(vec3(.46, .27, .045), vec3(.42, .15, .025), r(5)).mul(both(vec3(1.0), vec3(.12))));
    const o = new THREE.Mesh(g, m); o.frustumCulled = false; scene.add(o);
  }
}

// ------------------------------------------------------------------ walking
const within = (x, y, a, b, c, d) => x > a && x < b && y > c && y < d;
function surface(x, y) {                           // height in feet of what can be walked on at (x, y) feet
  if (within(x, y, SX0, SX1, -7.18, 0)) return y > -2.53 ? FL : LT + (FL - LT) * Math.max(0, (y + 7.18) / 4.65);
  if (within(x, y, 0, L, -.002, W)) return FL;
  if (within(x, y, TX0, TX1, TY0, -.001)) return LT;
  if (within(x, y, SX0, SX1, TY0 - 4.72, TY0 + .01)) return .72 + (LT - .72) * Math.min(1, (y - TY0 + 4.72) / 4.3);
  return groundH(x, y);
}
const WALLS = [[GX - .1, GX + .1, 0, 10.4], [GX - .1, GX + .1, 17.3, W], [21.6, 22.1, 10.2, 10.6], [18.6, 22, 9.95, 10.5], [18.6, 22, 17.2, 17.9], [L - .3, L, 0, W], [GX, L, 0, .4], [GX, L, W - .4, W],
  [40.04, 64.67, 13.2, 24.2], [40.04, 40.4, 12.05, 24.6], [64.3, 64.67, 12.05, 24.6], [67.8, 70.1, 2.3, 14.4], [65.2, 72, 19.3, 24], [44.3, 50.9, 8.3, 11.5], [54.3, 57.7, 5.5, 8.9], [59.9, 62.6, 3.9, 10.2],
  [54.3, 56.9, 1.7, 4.6], [28.1, 34.9, 18.3, 23.6], [29.3, 32.3, 1.1, 7.7], [32.3, 34.3, 3.4, 5.4], [0, .15, 0, W], ...[5.635, 27.64, 49.66, 71.67].flatMap((x) => [[x - .35, x + .35, -.7, 0], [x - .35, x + .35, W, W + .7]])];
const TRUNKS = [[44, -16.5, 2.1], [-34, 22, 1.4], [-30, -14, .6], [122, 34, 1.4], [102, -12, 1.4], [86, 6, .6], [47, 60, .6], [14, 74, 1.4], [47, 82, 1.4]];
function free(x, y, h) {
  const s = surface(x, y);
  if (Math.abs(s - h) > .95) return false;
  if (Math.hypot(x * F - 11, y * F - 1) > 33) return false;
  if (s > 4) for (const [a, b, c, d] of WALLS) if (within(x, y, a - .75, b + .75, c - .75, d + .75)) return false;
  return !TRUNKS.some(([a, b, r]) => Math.hypot(x - a, y - b) < r + .8);
}
function pick(o, d) {
  if (d.y > -.01) return null;
  for (let t = .4; t < 45; t += .06) {
    const x = (o.x + d.x * t) / F, y = -(o.z + d.z * t) / F;
    if ((o.y + d.y * t) / F <= surface(x, y)) return { x: x * F, z: -y * F, y: surface(x, y) * F };
  }
  return null;
}
// the teleport arc stops at the core and at the ceiling
const blocked = (x, y, z, inside) => surface(x, y) > 4 && ((x > 40.04 && x < 64.67 && y > 13.2 && y < 24.2) || (inside && z > 14.6));
export const walk = () => ({ surface, free, pick, blocked });
export const views = [
  ['South-west', [-44, -58], [22, 6], .06], ['River side', [30, -78], [31, 0], .09], ['Terrace', [-15.5, -18.5], [24, 5.5], .02], ['Porch', [4.5, 21], [40, 11], 0], ['Living room', [38.2, 4.2], [64, 9.6], -.07],
  ['Fireplace', [59.5, 2.4], [49, 14], -.12], ['Kitchen', [38.6, 26.2], [58, 21.5], -.08], ['Bedroom', [75.3, 26.2], [66, 9], -.1], ['Back', [100, 62], [42, 14], .07],
];
export function eye(x, y, h, dusk) {                  // the eye opens in the house by day, closes in the lit house at dusk
  const inn = within(x, y, GX, L, 0, W) && h > 4 ? 1 : 0, porch = !inn && within(x, y, 0, GX, 0, W) ? .35 : 0;
  return 1 + Math.max(inn, porch) * ((1 - dusk) * .8 + dusk * -.42);
}
