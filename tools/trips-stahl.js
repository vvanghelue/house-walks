// The same walks for the Stahl House: node tools/shots.mjs stahl-house out --views= --phone --eval="$(cat tools/trips-stahl.js)"
(() => {
  const F = .3048, P = { street: [-17, 88, -.8], carport: [-10, 60, 0], entrywalk: [-4, 46, 0], children: [10, 53, 0], wash: [4, 65, 0], master: [28, 57, 0], dressing: [45, 63.4, 0], bath: [55.5, 60, 0], guest: [43, 54.4, 0], corridor: [47, 51.4, 0], kitchen: [49, 35.5, 0], cook: [49, 43.4, 0], dining: [46, 23.5, 0], living: [49, 11.5, 0], glass: [53, 2.5, 0], terrace: [32, 24, 0], corner: [36, 13.2, -.3], pool: [-1.6, 32.2, -.3], middle: [23, 45.6, 0] };
  const put = (n) => { const [x, y, z] = P[n], h = tour.surface(x, y, z); Object.assign(tour.me, { x: x * F, z: -y * F, h }); tour.me.y = h * F; return h; }, out = [];
  const trip = (a, b) => {
    put(a); const [x, y, z] = P[b], h = tour.surface(x, y, z), t0 = performance.now(); tour.setGoal(x, y, h); const ms = performance.now() - t0, turns = tour.way?.length; let t = 0;
    while (tour.way && t < 150) { tour.step(.03); t += .03; }
    const d = Math.hypot(tour.me.x / F - x, tour.me.z / F + y), dh = Math.abs(tour.me.h - h); out.push(`${d < 1 && dh < .6 ? 'ok  ' : 'FAIL'} ${a} > ${b}: ${turns} legs, ${t.toFixed(0)} s, route in ${ms.toFixed(0)} ms, ends ${d.toFixed(1)} ft away at ${tour.me.x / F | 0},${-tour.me.z / F | 0},${tour.me.h.toFixed(1)}`);
  };
  for (const [a, b] of [['street', 'carport'], ['carport', 'entrywalk'], ['entrywalk', 'middle'], ['middle', 'living'], ['living', 'glass'], ['glass', 'kitchen'], ['kitchen', 'cook'], ['cook', 'dining'], ['dining', 'terrace'], ['terrace', 'corner'], ['corner', 'pool'], ['pool', 'terrace'], ['terrace', 'corridor'], ['corridor', 'guest'], ['guest', 'bath'], ['bath', 'dressing'], ['dressing', 'master'], ['master', 'children'], ['children', 'wash'], ['wash', 'street'], ['street', 'glass'], ['glass', 'street'], ['entrywalk', 'children'], ['middle', 'master']]) trip(a, b);
  return out;
})()
