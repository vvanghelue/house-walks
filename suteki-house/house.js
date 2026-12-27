// Suteki House: what the shared viewer needs to know about it. Dimensions in feet: x along the long wing, y towards the living room end, z = 0 on the living room floor.
import * as THREE from 'three/webgpu';
import { vec2, vec3, texture, attribute, positionWorld, normalWorld, mix, abs, smoothstep, step, varying } from 'three/tsl';
import { gridWalk } from '../shared/nav.js';
import { grass } from '../shared/grass.js';

export const title = 'Suteki House', loading = 'Loading the house, the garden and their light', exposure = [1.54, 4.92], tiles = 'cedar|deck|oak|joinery|slat|shingle|carved|wall|boulder|bark|mulch', twoSided = ['Woven shade', 'Light line', 'Dark bronze'];
export const room = { x: [.4, 32.4], y: [51.7, 79.8], z: [0, 12.6], eye: [16.4, 64, 5] }, horizon = .34, glow = .035;

const detail = ({ T, S, dec }, name, uv) => dec(texture(T[name], uv), S(name));      // mean 1
// the other rooms: [x0, x1, y0, y1, z0, z1]
export const halls = [[21.7, 59.6, .4, 28.4, -4, 16.4], [59.6, 88.3, .4, 31.9, -4, 16.4], [88.3, 94.6, .4, 23.9, -4, 13], [6.1, 21.7, .2, 51.2, 0, 16.6]];
// a texture on a rough surface: from above, and from the side
const wrapped = (K, name, size, w = positionWorld, n = abs(normalWorld)) => {
  if (K.LITE) return detail(K, name, mix(vec2(w.x.add(w.z.mul(.8)), w.y), w.xz, step(.7, n.y)).div(size));   // one read is enough in the headset
  const top = detail(K, name, w.xz.div(size)), side = detail(K, name, vec2(w.x.add(w.z.mul(.8)).div(size), w.y.div(size)));
  return mix(side, top, smoothstep(.55, .85, n.y));
};

export function materials(K) {
  const { both, wood, flat, tuv } = K, cedar = () => [wood('cedar', .128 * 19, .128 * 38), .03, 4.5], plain = (...c) => () => [flat(...c), 0, 0];
  const lamp = vec3(1, .72, .42);
  return {
    'Cedar boards X': cedar, 'Cedar boards Y': cedar, 'Cedar boards Z': cedar, 'Deck boards Y': () => [wood('deck', .14 * 17, .14 * 34), .02, 5], 'Oak floor Y': () => [wood('oak', .127 * 19, .127 * 38), .045, 2.8],
    'Carved cedar Z': () => [flat(.50, .335, .168).mul(detail(K, 'carved', tuv.div(2.4))), .03, 4.5], 'Yellow cedar': () => [wood('slat', 1.6, 3.2), 0, 0], 'Oak joinery': () => [wood('joinery', .9, 1.8), .04, 3],
    'Dark bronze': () => [flat(.020, .018, .017), .045, 3], 'Black wall': () => [flat(.022, .022, .023), .03, 4.5], 'Steel': () => [flat(.10, .10, .10), .5, 1.6], 'White paint': plain(.79, .775, .745), 'White ceiling': plain(.80, .79, .765), 'Roof shingles': () => [wood('shingle', 4, .99), 0, 0],
    'Concrete': () => [flat(.215, .195, .175).mul(mix(vec3(1), detail(K, 'boulder', tuv.div(4)), .4)), 0, 0], 'Garden wall': () => [flat(.235, .215, .185).mul(detail(K, 'wall', tuv.div(3))), 0, 0], 'Roof gravel': plain(.3, .29, .27),
    'White quartz': () => [flat(.80, .79, .77), .045, 1], 'Pale tile': () => [flat(.60, .58, .54), .04, 2], 'Ceramic': () => [flat(.80, .79, .76), .045, 1], 'Oatmeal wool': plain(.60, .55, .48), 'White linen': plain(.76, .74, .70), 'Rug': plain(.27, .235, .195), 'Woven shade': plain(.22, .25, .235),
    'Charcoal leather': () => [flat(.045, .045, .048), .04, 3], 'Dark clay': () => [flat(.075, .072, .070), .03, 4], 'Canvas': plain(.36, .36, .33), 'Screen': () => [flat(.012, .012, .014), .05, .6],
    'Light line': () => [flat(.8, .8, .78), 0, 0, both(lamp.mul(.6), lamp.mul(9))], 'Lamp glass': () => [flat(.8, .8, .78), 0, 0, both(vec3(1, .8, .55).mul(.3), vec3(1, .8, .55).mul(8))],
  };
}

// headset and phone: fewer, larger leaves
export const leafSize = 1.12, leafLod = [3.5, 9], leafMin = .19, leafShare = (x, y, h) => indoors(x, y, h) ? .55 : .8;
export const ground = (K, soil) => soil.mul(mix(vec3(1), wrapped(K, 'mulch', 1.6), .8));

export function scenery(K) {
  const { arr, man, scene, LITE, paint, both, dec } = K, LO = vec3(...man.box[0]), SPAN = vec3(...man.box[1].map((v, i) => v - man.box[0][i]));
  if (LITE) { grass(K, 9000, 5.5, .0058, .075); grass(K, 16000, 17, .0165, .075, true); } else { grass(K, 110000, 9, .0030, .075); grass(K, 170000, 32, .0085, .072); }
  // boulders and the stones of the dry stream: colour and light per vertex, grain from a texture
  const g = new THREE.BufferGeometry(), b = man.rock, s = man.light.rock, m = new THREE.MeshBasicNodeMaterial();
  for (const [n, C, name] of [['pos', Uint16Array, 'position'], ['nor', Int8Array, 'normal'], ['day', Uint8Array, 'day'], ['dusk', Uint8Array, 'dusk']]) g.setAttribute(name, new THREE.BufferAttribute(arr(C, b[n]), 4, true));
  g.setIndex(new THREE.BufferAttribute(arr(Uint32Array, b.idx), 1));
  m.positionNode = attribute('position', 'vec4').xyz.mul(SPAN).add(LO); m.colorNode = paint(varying(both(dec(attribute('day', 'vec4'), s[0]), dec(attribute('dusk', 'vec4'), s[1]))).mul(mix(vec3(1), wrapped(K, 'boulder', 2.6), .85)));
  const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.matrixAutoUpdate = false; scene.add(o);
}

// ------------------------------------------------------------------ walking
export const walk = (K) => gridWalk(K);
export const views = [
  ['Stream', [83, 121], [45, 45], -.03, -4.4], ['Veranda', [38.4, 76], [57, 34], -.03, 0], ['Outdoor room', [35, 47], [24, 36], .02, 0], ['Living room', [12.5, 63.5], [33, 58.5], .02, 0], ['Kitchen', [14.6, 77.4], [8.5, 56], -.04, 0],
  ['Entry', [20.3, 37], [9.5, 27], .0, 0], ['Long hall', [30.5, 25.9], [66, 26.6], -.04, 0], ['Master bedroom', [73.8, 29.6], [86, 18.5], .04, -4], ['Study', [64, 19], [58, 33], -.12, 6.5], ['Street', [-17, -14], [12, 14], .02, 2.4],
];
// [x0, x1, y0, y1, floor, ceiling, gain by day, gain at dusk]: the eye opens in the rooms by day. First match wins.
const ZONES = [
  [.3, 16.6, 51.2, 80, -.5, 17, 2.8, .8], [16.6, 32.6, 51.2, 80, -.5, 17, 2.1, .8], [21.6, 33, 30, 51.2, -.5, 15, 1.35, .9], [9, 21.7, 23, 51.3, -.5, 17, 3.0, .8], [5.9, 21.6, 0, 12.6, 1, 13, 2.2, .85], [16, 21.6, 12, 23, -.5, 13, 4, .85], [26.4, 71, 5.8, 32, 5, 17, 3.2, .85], [21.6, 59.7, 16, 28.6, -4.5, 17, 3.2, .85], [21.6, 34, 0, 23, -.5, 17, 3.2, .85],
  [34, 75, 0, 16, 5, 17, 2.6, .85], [74.6, 94.8, 0, 24, 5, 14, 2.4, .85], [59.5, 71.3, 15.6, 32.1, -4.5, 6, 2.9, .85], [71, 88.4, 15.6, 32.1, -4.5, 16, 3.6, .85], [66.5, 94.8, 0, 24, -6.5, 5.5, 3.4, .85],
];
const zone = (x, y, h) => ZONES.find(([a, b, c, d, u, v]) => x > a && x < b && y > c && y < d && h > u && h < v), indoors = (x, y, h) => !!zone(x, y, h);
export function eye(x, y, h, dusk) { const z = zone(x, y, h); return z ? z[6] + (z[7] - z[6]) * dusk : 1; }
