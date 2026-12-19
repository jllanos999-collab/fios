// Renderiza el tutorial cuadro a cuadro (Fia 3D + teléfono + textos) a out/tutorial/frames/NNNNN.jpg.
// Uso: NODE_PATH=$(npm root -g) node render.mjs [desde] [hasta] [--cada=K] [--png]
//   desde/hasta en cuadros (30 por segundo). Para renderizar por partes en paralelo, cada parte
//   recorre antes los cuadros anteriores sin dibujarlos, así todo sale idéntico.
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
import http from 'http'; import fs from 'fs'; import path from 'path';
import { build, OUT } from './linea.mjs';
const HERE = path.dirname(new URL(import.meta.url).pathname), ROOT = path.resolve(HERE, '../../..');
const args = process.argv.slice(2).filter((a) => !a.startsWith('--'));
const opt = Object.fromEntries(process.argv.slice(2).filter((a) => a.startsWith('--')).map((a) => { const [k, v] = a.slice(2).split('='); return [k, v ?? true]; }));
const TL = build(); const N = Math.round(TL.total * TL.fps);
const from = +(args[0] ?? 0), to = Math.min(N, +(args[1] ?? N)), every = +(opt.cada || 1);
const port = 8793 + (+opt.puerto || 0);

// cuadros repetidos de la app (mismo archivo): se cargan una sola vez
const maps = {};
for (const s of TL.scenes) if (s.app) {
  const dir = path.join(OUT, 'app', s.id); const fs_ = fs.readdirSync(dir).filter((f) => f.endsWith('.jpg')).sort();
  const seen = new Map(); maps[s.id] = fs_.map((f, i) => { const ino = fs.statSync(path.join(dir, f)).ino; if (!seen.has(ino)) seen.set(ino, i); return seen.get(ino); });
}
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.vrm': 'application/octet-stream' };
const srv = http.createServer((q, r) => { let f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0]));
  fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); }).listen(port);
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await b.newPage({ viewport: { width: 540, height: 960 }, deviceScaleFactor: 2 });
page.on('pageerror', (e) => console.log('PAGEERR', e.message)); page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') console.log('CONSOLE', m.text().slice(0, 200)); });
await page.goto(`http://localhost:${port}/tools/video/tutorial/escena.html`);
await page.waitForFunction(() => window.ready, null, { timeout: 180000 });
await page.evaluate(([tl, maps]) => setup(tl, maps), [TL, maps]);
await page.evaluate(() => preroll(45));
const dir = path.join(OUT, opt.dir || 'frames'); fs.mkdirSync(dir, { recursive: true });
const t0 = Date.now();
if (from > 0) { for (let n = 0; n < from; n += 30) await page.evaluate(([a, z]) => (async () => { for (let k = a; k < z; k++) await renderFrame(k, { skip: true }); })(), [n, Math.min(from, n + 30)]); }
console.log(`listo para cuadro ${from} en ${((Date.now() - t0) / 1000).toFixed(1)} s`);
let done = 0; const t1 = Date.now();
for (let n = from; n < to; n++) {
  const draw = (n - from) % every === 0;
  await page.evaluate(([n, skip]) => renderFrame(n, { skip }), [n, !draw]);
  if (!draw) continue;
  await page.screenshot({ path: path.join(dir, String(n).padStart(5, '0') + (opt.png ? '.png' : '.jpg')), type: opt.png ? 'png' : 'jpeg', quality: opt.png ? undefined : 93 });
  done++;
  if (done % 30 === 0) console.log(`cuadro ${n} · ${((Date.now() - t1) / done).toFixed(0)} ms por cuadro`);
}
console.log(`HECHO ${from}-${to} (${done} cuadros) en ${((Date.now() - t0) / 1000).toFixed(0)} s`);
await b.close(); srv.close();
