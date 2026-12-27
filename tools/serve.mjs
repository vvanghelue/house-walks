// The site as static files, for the test tools and for local viewing: node tools/serve.mjs [port]
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
export const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.webp': 'image/webp', '.jpg': 'image/jpeg' };
export const serve = (port = 0) => new Promise((ok, no) => {
  const s = http.createServer((q, r) => {
    const f = path.join(ROOT, decodeURIComponent(new URL(q.url, 'http://x').pathname).replace(/\/$/, '/index.html'));
    if (!f.startsWith(ROOT + path.sep) || !TYPE[path.extname(f)] || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
    r.writeHead(200, { 'content-type': TYPE[path.extname(f)], 'cache-control': 'no-store' }); fs.createReadStream(f).pipe(r);
  });
  s.on('error', no); s.listen(port, '127.0.0.1', () => ok({ port: s.address().port, close: () => { s.close(); s.closeAllConnections(); } }));
});
if (process.argv[1] === fileURLToPath(import.meta.url)) console.log(`http://localhost:${(await serve(+process.argv[2] || 8080)).port}/`);
