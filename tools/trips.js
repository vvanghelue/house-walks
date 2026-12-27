// Walks between places of a house without drawing: node tools/shots.mjs <house> out --views= --phone --eval="$(cat tools/trips.js)" with window.TRIPS set before, or the defaults below ([name, x, y, z] in feet)
(() => {
  const F = .3048, P = { lawn: [-14, 36, 1.6], street: [-17, -14, 2.4], porch: [5, 27, 0], foyer: [16, 30, 0], living: [20, 76.5, 0], veranda: [38.4, 76, 0], outdoor: [35, 47, 0], hall: [31, 25.9, 0], lowdeck: [57, 33, -4], master: [73.8, 29.6, -4], eastdeck: [93, 30, -4], lowlawn: [65, 45, -5], uplawn: [45, 60, -2.4], stream: [83, 121, -4.4], study: [64, 19, 6.5], guest: [12, 8, 2] };
  const put = (n) => { const [x, y, z] = P[n], h = tour.surface(x, y, z); Object.assign(tour.me, { x: x * F, z: -y * F, h }); tour.me.y = h * F; return h; }, out = [];
  const trip = (a, b) => {
    put(a); const [x, y, z] = P[b], h = tour.surface(x, y, z), t0 = performance.now(); tour.setGoal(x, y, h); const ms = performance.now() - t0, turns = tour.way?.length; let t = 0;
    while (tour.way && t < 150) { tour.step(.03); t += .03; }
    const d = Math.hypot(tour.me.x / F - x, tour.me.z / F + y), dh = Math.abs(tour.me.h - h); out.push(`${d < 1 && dh < .6 ? 'ok  ' : 'FAIL'} ${a} > ${b}: ${turns} legs, ${t.toFixed(0)} s, route in ${ms.toFixed(0)} ms, ends ${d.toFixed(1)} ft away at ${tour.me.x / F | 0},${-tour.me.z / F | 0},${tour.me.h.toFixed(1)}`);
  };
  for (const [a, b] of [['lowdeck', 'outdoor'], ['outdoor', 'lowdeck'], ['lawn', 'porch'], ['lawn', 'foyer'], ['foyer', 'street'], ['street', 'foyer'], ['foyer', 'living'], ['living', 'veranda'], ['veranda', 'uplawn'], ['uplawn', 'veranda'], ['uplawn', 'lowlawn'], ['lowlawn', 'lowdeck'], ['lowlawn', 'eastdeck'], ['hall', 'master'], ['master', 'eastdeck'], ['master', 'stream'], ['stream', 'study'], ['study', 'guest'], ['guest', 'street'], ['street', 'stream']]) trip(a, b);
  return out;
})()
