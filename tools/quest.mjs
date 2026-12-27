// Frame rate on a real Quest 3 over USB: node tools/quest.mjs <house> [--views=0,1,4:1] [--secs=3] [--free] [--parts] [--levels] [--shot=prefix] [--url=https://...]
// The headset does not have to be worn: its proximity sensor is simulated during the test and always set back to normal at the end.
import { execFileSync } from 'node:child_process'; import fs from 'node:fs'; import { serve } from './serve.mjs';
const [house, ...o] = process.argv.slice(2), opt = Object.fromEntries(o.map((x) => x.replace(/^--/, '').split(/=(.*)/s))), PORT = 8123, DEV = 9471, nap = (ms) => new Promise((r) => setTimeout(r, ms));
const adb = (...a) => { try { return execFileSync('adb', a, { encoding: 'utf8', timeout: 8000, maxBuffer: 1e8, stdio: ['ignore', 'pipe', 'ignore'] }); } catch { return ''; } }, sh = (c) => adb('shell', c);
if (!/\tdevice\b/.test(adb('devices'))) { console.log('no headset'); process.exit(2); }
const srv = await serve(PORT); let tab = null, page = null, ended = false;
async function end(code) {
  if (ended) return; ended = true;
  try { await Promise.race([page?.ev('tour.vr?.on && tour.renderer.xr.getSession().end();1'), nap(1500)]); if (tab) await fetch(`http://localhost:${DEV}/json/close/${tab}`); } catch { /* already gone */ }
  sh('am broadcast -a com.oculus.vrpowermanager.automation_disable'); adb('reverse', '--remove', `tcp:${PORT}`); adb('forward', '--remove', `tcp:${DEV}`);
  console.log('sensor:', sh('dumpsys vrpowermanager | grep -i "virtual prox"').trim() || 'normal', '| battery', sh('dumpsys battery | grep level').trim()); srv.close(); process.exit(code);
}
for (const s of ['SIGINT', 'SIGTERM']) process.on(s, () => end(1));
process.on('uncaughtException', (e) => { console.log(String(e.stack).slice(0, 500)); end(1); }); process.on('unhandledRejection', (e) => { console.log(String(e?.stack ?? e).slice(0, 500)); end(1); });
setTimeout(() => { console.log('took too long'); end(1); }, +(opt.max ?? 110) * 1000);
async function connect(ws) {
  const s = new WebSocket(ws); await new Promise((r, j) => { s.onopen = r; s.onerror = () => j(new Error('devtools')); }); let id = 0; const w = new Map(), logs = [];
  s.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id) w.get(d.id)?.(d); else if (d.method === 'Runtime.exceptionThrown') logs.push('EXC ' + (d.params.exceptionDetails.exception?.description ?? '').slice(0, 500)); else if (d.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(d.params.type)) logs.push(d.params.args.map((a) => a.value ?? a.description).join(' ').slice(0, 500)); };
  const send = (method, params = {}) => new Promise((r) => { const i = ++id; w.set(i, r); s.send(JSON.stringify({ id: i, method, params })); }); await send('Runtime.enable');
  return { logs, ev: async (x) => { const d = await send('Runtime.evaluate', { expression: x, awaitPromise: true, returnByValue: true, userGesture: true }); return d.result?.exceptionDetails ? 'ERR ' + (d.result.exceptionDetails.exception?.description ?? '').slice(0, 300) : d.result?.result?.value; } };
}
const hide = (n, e) => [n, `(window.hid=${e}).forEach(o=>{o.visible=false});1`, 'hid.forEach(o=>{o.visible=true});1'], KIDS = 'tour.scene.children.filter(o=>o.isMesh)';
const PARTS = [hide('leaves', 'tour.cells.filter(e=>!e.w).map(e=>e.o)'), hide('wood', 'tour.cells.filter(e=>e.w).map(e=>e.o)'), hide('stones', `${KIDS}.filter(o=>o.geometry.attributes.sa)`), hide('water', `${KIDS}.filter(o=>o.renderOrder>4.7&&o.renderOrder<5)`),
  hide('house', `${KIDS}.filter(o=>o.geometry.attributes.luv&&o.renderOrder!==5)`), hide('rocks and ground', `${KIDS}.filter(o=>!o.geometry.attributes.luv&&!o.geometry.attributes.sa&&!(o.renderOrder>4.7&&o.renderOrder<=5)&&!tour.cells.some(e=>e.o===o))`), hide('anything', KIDS), hide('glass', `${KIDS}.filter(o=>o.renderOrder===5)`), ['full edges (foveation 1)', 'tour.renderer.xr.setFoveation(1);1', 'tour.renderer.xr.setFoveation(0);1']];
sh('am broadcast -a com.oculus.vrpowermanager.prox_close'); sh('input keyevent KEYCODE_WAKEUP');
const state = () => sh('dumpsys vrpowermanager | grep "^State"').trim(); for (let i = 0; i < 12 && !/_MOUNTED/.test(state()); i++) await nap(1000);
await nap(3500); console.log(state(), '|', sh('dumpsys power | grep mWakefulness=').trim());
const url = `${opt.url ?? `http://localhost:${PORT}/${house}/`}?t=${Date.now()}`;
adb('reverse', `tcp:${PORT}`, `tcp:${PORT}`); adb('forward', `tcp:${DEV}`, 'localabstract:chrome_devtools_remote'); sh(`am start -a android.intent.action.VIEW -d '${url}' com.oculus.browser`);
for (let i = 0; i < 25 && !page; i++) { await nap(1000); try { const t = (await (await fetch(`http://localhost:${DEV}/json`)).json()).find((x) => x.type === 'page' && x.url === url); if (t) { tab = t.id; page = await connect(t.webSocketDebuggerUrl); } } catch { /* the browser is starting */ } }   // only the page of this test, never the other tabs
if (!page) { console.log('the page did not open'); await end(3); }
const t0 = Date.now(); while (await page.ev('!!window.tour?.ready') !== true) { if (Date.now() - t0 > 50000) { console.log('NOT READY', await page.ev('document.getElementById("msg")?.textContent'), page.logs); await end(4); } await nap(500); }
console.log('ready', Date.now() - t0, 'ms'); await page.ev('{const r=tour.renderer,f=r.render.bind(r);window.cpu=[];r.render=(...a)=>{const t=performance.now();f(...a);cpu.push(performance.now()-t)};1}'); await page.ev(`tour.vr.pin=${!('free' in opt)};1`);
for (let i = 0; i < 4 && await page.ev('tour.vr.on') !== true; i++) { await page.ev('tour.vr.error=null;tour.vr.enter()'); await nap(3500); }
console.log('session', await page.ev('JSON.stringify({on:tour.vr.on,err:tour.vr.error,size:tour.vr.size,multiview:tour.renderer.xr.useMultiview(),hz:tour.renderer.xr.getSession()?.frameRate,seen:tour.renderer.xr.getSession()?.visibilityState})'));
if (await page.ev('tour.vr.on') !== true) await end(5);
for (const v of (opt.views ?? '0,4').split(',')) {
  const [i, d = 0] = v.split(':').map(Number); await page.ev(`tour.dusk=${d};tour.vr.jump(${i});1`); await nap('free' in opt ? 6000 : 1800); adb('logcat', '-c'); await page.ev('tour.vr.log=[];cpu.length=0;1'); await nap(+(opt.secs ?? 3) * 1000);
  const l = JSON.parse(await page.ev('JSON.stringify(tour.vr.log)') || '[]'), t = l.slice(1).map((x, k) => x - l[k]).sort((a, b) => a - b), r = JSON.parse(await page.ev('JSON.stringify([tour.renderer.info.render.drawCalls,tour.renderer.info.render.triangles,tour.vr.level,cpu.reduce((a,b)=>a+b,0)/Math.max(1,tour.vr.log.length)])'));
  const m = adb('logcat', '-d', '-s', 'VrApi').split('\n').filter((x) => x.includes('FPS=')).at(-1)?.match(/(FPS|GPU%|App|Stale)=[^,]*/g)?.join(' ') ?? '';
  console.log(`view ${v}: ${(1000 * t.length / (l.at(-1) - l[0])).toFixed(1)} fps, p95 ${t[Math.floor(t.length * .95)]?.toFixed(1)} ms, ${r[0]} draws, ${(r[1] / 1e3).toFixed(0)}k triangles, quality level ${r[2]}, drawing takes the processor ${r[3].toFixed(1)} ms | ${m}`);
  if ('levels' in opt) for (let q = 1; q < 8; q++) {       // every quality level, held
    await page.ev(`tour.vr.set(${q});1`); await nap(700); adb('logcat', '-c'); await page.ev('tour.vr.log=[];1'); await nap(2000);
    const g = JSON.parse(await page.ev('JSON.stringify(tour.vr.log)')), d = g.slice(1).map((x, k) => x - g[k]), a = adb('logcat', '-d', '-s', 'VrApi').match(/(App|GPU%)=[^,]*/g)?.slice(-2).join(' '); console.log(`   level ${q}: ${(1000 * d.length / (g.at(-1) - g[0])).toFixed(1)} fps, late frames ${d.filter((x) => x > 16).length} of ${d.length} ${a ?? ''}`);
  }
  if ('parts' in opt) for (const [n, on, off] of PARTS) {   // what each part of the scene costs: hide it, measure, show it again
    await page.ev(on); await nap(500); await page.ev('tour.vr.log=[];1'); adb('logcat', '-c'); await nap(1300);
    const g = JSON.parse(await page.ev('JSON.stringify(tour.vr.log)')), a = adb('logcat', '-d', '-s', 'VrApi').match(/App=[^,]*/g)?.at(-1); await page.ev(off); console.log(`   without ${n}: ${(1000 * (g.length - 1) / (g.at(-1) - g[0])).toFixed(1)} fps ${a ?? ''}`);
  }
  if (opt.shot) { try { fs.writeFileSync(`${opt.shot}-${i}${d ? 'd' : ''}.png`, execFileSync('adb', ['exec-out', 'screencap', '-p'], { maxBuffer: 1e8, timeout: 9000 })); } catch { console.log('no screenshot'); } }
}
if (page.logs.length) console.log('messages', [...new Set(page.logs)].slice(0, 6)); await end(0);
