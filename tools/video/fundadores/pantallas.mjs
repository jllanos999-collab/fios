// Pantallas del teléfono para el video de fundadores: la app y la solicitud reales con datos de ejemplo (Ana Pérez).
// No graba en vivo: guarda cada estado (letra escrita, trazo de la firma, misión lista…) y la escena elige cuál mostrar.
// Nunca salen el enlace, el teléfono de contacto ni los cupos. Uso: NODE_PATH=$(npm root -g) node pantallas.mjs [parte,parte]
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
import http from 'http'; import fs from 'fs'; import path from 'path';
const HERE = path.dirname(new URL(import.meta.url).pathname), ROOT = path.resolve(HERE, '../../..'), OUT = path.join(HERE, '../out/fundadores/app'), PORT = 8797;
const APK = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8').replace('const APK_BUILD=0;', 'const APK_BUILD=42;');
const T = { '.html': 'text/html; charset=utf-8', '.png': 'image/png', '.js': 'text/javascript', '.json': 'application/json', '.webmanifest': 'application/json' };
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]); if (u === '/app.html') { r.writeHead(200, { 'content-type': T['.html'] }); return r.end(APK); }
  const f = u.startsWith('/__/') ? path.join(HERE, u.slice(4)) : path.join(ROOT, u); fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); r.end(e ? '' : d); }); }).listen(PORT);
const b = await chromium.launch(), ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, locale: 'es-DO', timezoneId: 'America/Santo_Domingo', userAgent: 'Mozilla/5.0 (Linux; Android 14; SM-A546B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36' });
await ctx.addInitScript(() => { if (location.pathname === '/app.html') window.Capacitor = { isNativePlatform: () => true, getPlatform: () => 'android', Plugins: {} }; });
await ctx.route((u) => u.hostname !== 'localhost', (r) => { const P = new URL(r.request().url()).pathname, J = (o) => r.fulfill({ status: 200, contentType: 'application/json', headers: { 'access-control-allow-origin': '*', 'access-control-allow-headers': '*' }, body: JSON.stringify(o) });
  if (P.includes('/beta/link')) return J({ ok: 1, name: 'Ana', n: 0 }); if (P.includes('/beta/')) return J({ ok: 1, open: true }); return r.abort(); });
const page = await ctx.newPage(); page.on('pageerror', (e) => console.log('PAGEERR', e.message));
let dir, n = 0; const wait = (ms) => page.waitForTimeout(ms);
const clip = (id) => { dir = path.join(OUT, id); fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true }); n = 0; };
const foto = () => page.screenshot({ path: path.join(dir, String(n++).padStart(3, '0') + '.jpg'), type: 'jpeg', quality: 92 });
const D = 864e5, now = Date.now(), tx = [['Depósito', 45000, 1, 'Salario', 6], ['Retiro', 1850, -1, 'Supermercado', 4], ['Retiro', 700, -1, 'Internet', 2]].map(([k, a, s, t, d]) => ({ t: now - d * D, k, a, s, n: t }));
const ST = { ob: 9, has: 1, sess: 1, user: 'Ana', full: 'Ana Pérez', email: 'ana@correo.com', cur: 'DOP', ef: 32000, em: 9000, inv: 0, inc: 45000, tc: 1, lang: 'es', aiOn: 1, snd: 0, fiaOk: 1, goals: [{ n: 'Fondo de emergencia', t: 150000, saved: 9000 }], tx, hist: [] };
async function app(setup, ms = {}, z = {}) { await page.goto(`http://localhost:${PORT}/app.html`);
  await page.evaluate(([s, ms]) => { localStorage.clear(); localStorage.setItem('fios_sim_v1', JSON.stringify(s)); localStorage.setItem('fios_beta', JSON.stringify({ ok: 1, linked: 1, id: 'FND-ABC234', start: Date.now(), ms, f: {} })); }, [{ ...ST, ...z }, ms]);
  await page.reload(); await wait(500); await page.addStyleTag({ content: '*{transition:none!important;animation:none!important;caret-color:transparent!important}#bugb{display:none!important}' }); if (setup) await page.evaluate(setup); await wait(350); await page.evaluate(() => document.querySelectorAll('.toast').forEach((x) => x.remove())); }

const E = {
  fan: async () => { clip('fan'); // inicio, presupuesto y chat con Fia
    await app(() => window.scrollTo(0, 0), { m1: 1 }); await foto();
    await app(() => { PT = 'Presupuesto'; go('plan'); }, { m1: 1 }); await foto();
    await app(() => { const n = Date.now(); CH.length = 0; CH.push([0, '¡Hola, Ana! ¿En qué puedo ayudarte hoy?', 1, 'happy', n], [1, '¿Cómo llego a fin de mes?', 0, '', n], [0, 'Tienes RD$32,000 en Efectivo. Aparta primero tus gastos fijos y te digo cuánto puedes gastar por día. ¿Lo preparo?', 1, 'happy', n]); go('ai'); }, { m1: 1 }); await foto(); },
  solicitud: async () => { clip('solicitud'); await page.goto(`http://localhost:${PORT}/beta.html`); await wait(400); await page.addStyleTag({ content: '*{caret-color:transparent!important}' });
    await page.evaluate(() => { document.getElementById('go').click(); window.scrollTo(0, 0); }); await wait(200); await foto();
    for (const [s, v] of [['fn', 'Ana Pérez'], ['fe', 'ana@correo.com'], ['fc', 'Santiago'], ['fd', 'Samsung A54'], ['fw', 'Quiero organizar mejor mi dinero.']]) { const k = v.length > 20 ? 4 : 2;
      for (let i = k; ; i += k) { await page.evaluate(([s, v]) => { const e = document.getElementById(s); e.value = v; e.focus({ preventScroll: true }); }, [s, v.slice(0, i)]); await foto(); if (i >= v.length) break; } }
    const f = n; await page.evaluate(() => { document.getElementById('nx').click(); }); await wait(200);
    await page.evaluate(() => { const a = document.getElementById('ag'); a.scrollTop = a.scrollHeight; a.dispatchEvent(new Event('scroll')); }); await wait(350);
    await page.evaluate(() => { document.querySelectorAll('.chk input').forEach((c) => { c.checked = true; }); document.getElementById('ty').value = 'Ana Pérez'; document.getElementById('sig').scrollIntoView({ block: 'center' }); }); await wait(150); await foto();
    const N = 22; await page.evaluate(() => { const c = document.getElementById('sig'), r = c.getBoundingClientRect(); window.__ev = (t, x, y) => c.dispatchEvent(new PointerEvent(t, { bubbles: true, clientX: r.left + x * r.width, clientY: r.top + y * r.height, pointerId: 1, pointerType: 'touch', isPrimary: true, buttons: 1 })); c.setPointerCapture = () => {}; });
    // firma: "Ana P." en cursiva, trazo a trazo
    const P = []; for (let i = 0; i <= 220; i++) { const t = i / 220, a = t * Math.PI * 11; P.push([0.1 + 0.74 * t + 0.035 * Math.sin(a), 0.52 - 0.2 * Math.cos(a) * (0.55 + 0.45 * Math.sin(t * 9 + 1)) + 0.05 * Math.sin(t * 5)]); }
    await page.evaluate((p) => __ev('pointerdown', p[0], p[1]), P[0]); for (let k = 0; k < N; k++) { await page.evaluate((ps) => ps.forEach((p) => __ev('pointermove', p[0], p[1])), P.slice(k * 10, k * 10 + 11)); await foto(); } console.log('solicitud: firma desde el estado', f, 'total', n); },
  mensaje: async () => { clip('mensaje'); await page.goto(`http://localhost:${PORT}/__/mensaje.html`); await wait(400); for (let k = 0; k < 5; k++) { await page.evaluate((k) => paso(k), k); await foto(); } },
  misiones: async () => { clip('misiones'); const ids = ['m1', 'm6', 'm4', 'm2', 'm3', 'm5'];
    await app(() => { window.checkMissions = () => {}; go('missions'); window.scrollTo(0, 0); }, {}, { fiaOk: 1 });
    for (let k = 0; k <= 6; k++) { await page.evaluate((l) => { BET.ms = Object.fromEntries(l.map((i) => [i, 1])); render(); window.scrollTo(0, 60); document.querySelectorAll('.toast').forEach((x) => x.remove()); }, ids.slice(0, k)); await wait(60); await foto(); }
    await page.evaluate(() => { bugSheet(); document.getElementById('bgt').value = 'confusion'; }); await wait(250); await foto(); const t = 'No entendí cómo cambiar mi meta';
    for (let i = 3; ; i += 3) { await page.evaluate((v) => { document.getElementById('bgc').value = v; }, t.slice(0, i)); await foto(); if (i >= t.length) break; }
    await page.evaluate(() => { document.querySelectorAll('.sh').forEach((x) => x.remove()); toast('Reporte enviado. ¡Gracias!'); }); await wait(200); await foto(); console.log('misiones: total', n); },
  tarjeta: async () => { clip('tarjeta'); await page.setViewportSize({ width: 390, height: 844 }); await app(() => { BET.n = 0; document.documentElement.style.zoom = 2; const d = document.createElement('div'); d.id = 'zz'; d.style.cssText = 'position:fixed;inset:0;z-index:99999;background:transparent;display:flex;align-items:center;justify-content:center'; d.innerHTML = '<div id="cz" style="width:358px"><style>.cvl{gap:0!important}.cvl .lg2{margin-right:9px}.cvl .dot{margin:0}</style>' + (typeof ic === 'function' ? ic(founderCard()) : founderCard()) + '</div>'; document.body.appendChild(d); document.getElementById('app').style.display = 'none'; const nv = document.getElementById('nav'); if (nv) nv.style.display = 'none'; document.body.style.background = document.documentElement.style.background = 'transparent'; });
    await page.setViewportSize({ width: 1000, height: 800 }); await page.waitForTimeout(400); const c = await page.$('#cz .cv'); fs.writeFileSync(path.join(dir, 'info.json'), JSON.stringify(await c.evaluate((e) => ({ ...e.getBoundingClientRect().toJSON(), radius: getComputedStyle(e).borderRadius, html: e.outerHTML.slice(0, 900) })))); await c.screenshot({ path: path.join(dir, 'carta.png'), omitBackground: true }); },
};
for (const k of process.argv[2] ? process.argv[2].split(',') : Object.keys(E)) { try { await E[k](); console.log('listo', k, n); } catch (e) { console.log('ERR', k, e.message.split('\n').slice(0, 3).join(' | ')); } }
await b.close(); srv.close();
