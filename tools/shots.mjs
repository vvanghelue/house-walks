// Pictures of a house in a private Chrome: node tools/shots.mjs <house> <out prefix> [--size=1200x750] [--views=0:0,4:1] [--phone] [--xr] [--eval=js] [--url=https://...]     (view:dusk)
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { createRequire } from 'node:module'; import { serve, ROOT } from './serve.mjs';
const puppeteer = createRequire(ROOT + '/node_modules/')('puppeteer-core'), [house, out, ...o] = process.argv.slice(2), opt = Object.fromEntries(o.map((x) => x.replace(/^--/, '').split(/=(.*)/s)));
const phone = 'phone' in opt, [w, h] = (opt.size ?? (phone ? '412x800' : '1200x750')).split('x').map(Number), srv = await serve(), dir = fs.mkdtempSync(path.join(os.tmpdir(), 'shots-')); let code = 0;
const b = await puppeteer.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: 'new', userDataDir: dir, defaultViewport: { width: w, height: h, deviceScaleFactor: phone ? 2 : 1, hasTouch: phone, isMobile: phone }, args: ['--enable-unsafe-webgpu', '--no-first-run'] });
try {
  const p = await b.newPage(), seen = new Set(), t0 = Date.now();
  p.on('console', (m) => { const t = m.text().slice(0, 900); if (/error|warn/.test(m.type()) && !/favicon|404/.test(t) && !seen.has(t) && seen.size < 8) { seen.add(t); console.log(m.type(), t); } });
  let broken = null; p.on('pageerror', (e) => { broken = e; console.log('PAGEERROR', (e.stack || e.message).slice(0, 900)); });
  if ('xr' in opt) await p.evaluateOnNewDocument(() => { const t = new EventTarget(); t.isSessionSupported = async () => true; t.requestSession = async () => { throw new Error('no headset here'); }; Object.defineProperty(navigator, 'xr', { value: t }); });   // the headset build without a headset
  await p.goto(opt.url ?? `http://localhost:${srv.port}/${house}/${opt.query ?? ''}`);
  await Promise.race([p.waitForFunction(() => window.tour?.ready, { timeout: 45000, polling: 200 }), new Promise((_, no) => { const k = setInterval(() => { if (broken) { clearInterval(k); no(broken); } }, 300); k.unref(); })]).catch(async () => { throw new Error('NOT READY ' + await p.evaluate(() => document.getElementById('msg')?.textContent)); });
  console.log('ready', Date.now() - t0, 'ms', await p.evaluate(() => tour.renderer.backend.constructor.name)); await p.evaluate(() => { tour.pin = true; });
  for (const v of (opt.views ?? '0:0').split(',').filter(Boolean)) {
    const [i, d = 0] = v.split(':').map(Number); await p.evaluate((i, d) => { tour.go(i, true); tour.dusk = d; }, i, d); await new Promise((r) => setTimeout(r, 1100)); await p.screenshot({ path: `${out}-${i}${d ? 'd' : ''}.png` });
  }
  if (opt.eval) console.log(JSON.stringify(await p.evaluate(opt.eval)));
} catch (e) { console.log(String(e.message)); code = 1; } finally { await b.close(); srv.close(); fs.rmSync(dir, { recursive: true, force: true }); }
process.exit(code);
