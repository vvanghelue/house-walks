// The picture curve in plain JavaScript (AgX as in three.js, then a little contrast and saturation): linear light in, display values out.
// Used to fill the colour cube of the headset view (viewer.js) and to store ready-made leaf colours (web_pack_vr.mjs).
export const E_DAY = 1.27, E_DUSK = 3.36;          // camera exposure of the two states, outdoors
const mul = (m, r, g, b) => [m[0] * r + m[3] * g + m[6] * b, m[1] * r + m[4] * g + m[7] * b, m[2] * r + m[5] * g + m[8] * b], c01 = (x) => Math.min(1, Math.max(0, x));
const TO = [.6274, .0691, .0164, .3293, .9195, .0880, .0433, .0113, .8956], FROM = [1.6605, -.1246, -.0182, -.5876, 1.1329, -.1006, -.0728, -.0083, 1.1187];
const IN = [.856627153315983, .137318972929847, .11189821299995, .0951212405381588, .761241990602591, .0767994186031903, .0482516061458583, .101439036467562, .811302368396859];
const OUT = [1.1271005818144368, -.1413297634984383, -.14132976349843826, -.11060664309660323, 1.157823702216272, -.11060664309660294, -.016493938717834573, -.016493938717834257, 1.2519364065950405];
const curve = (v) => { const x = c01((Math.log2(Math.max(v, 1e-10)) + 12.47393) / 16.5); return 15.5 * x ** 6 - 40.14 * x ** 5 + 31.96 * x ** 4 - 6.868 * x ** 3 + .4298 * x * x + .1191 * x - .00232; };
export function grade(r, g, b) {
  const e = mul(FROM, ...mul(OUT, ...mul(IN, ...mul(TO, r, g, b)).map(curve)).map((v) => Math.max(0, v) ** 2.2)).map(c01).map((v) => v <= .0031308 ? v * 12.92 : 1.055 * v ** .41666 - .055).map((v) => v + (v * v * (3 - 2 * v) - v) * .22);
  const l = e[0] * .2126 + e[1] * .7152 + e[2] * .0722; return e.map((v) => l + (v - l) * 1.06);
}
