// Graba la pantalla del teléfono escena por escena. Cada toque cae en la palabra exacta del guion
// (tiempos de la voz de ElevenLabs). Salida: out/tutorial/app/<escena>/00000.jpg… a 30 cuadros por segundo.
// Uso: NODE_PATH=$(npm root -g) node grabar.mjs            (todas las escenas, en orden)
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
import http from 'http'; import fs from 'fs'; import path from 'path';
import { build, timeOf, OUT } from './linea.mjs';
const HERE = path.dirname(new URL(import.meta.url).pathname), ROOT = path.resolve(HERE, '../../..');
const APP = 'http://localhost:8792/';
const UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1';
const TL = build(); const FPS = TL.fps;

// respuesta de ejemplo de Fia (los datos del video son inventados)
const FIA_REPLY = '¡Claro, Ana! Tus gastos fijos se llevan cerca del 69 % de tus ingresos. Te sugiero apartar 2,000 al mes para tu fondo de emergencia y revisar si puedes bajar algún servicio. ¿Te preparo ese aporte?';

const srv = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]);
  let f = u.startsWith('/__/') ? path.join(HERE, u.slice(4)) : path.join(ROOT, u); if (f.endsWith('/')) f += 'index.html';
  fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); return; }
    const ty = f.endsWith('.html') ? 'text/html; charset=utf-8' : f.endsWith('.png') ? 'image/png' : f.endsWith('.json') || f.endsWith('.webmanifest') ? 'application/json' : f.endsWith('.js') ? 'text/javascript' : 'application/octet-stream';
    r.writeHead(200, { 'content-type': ty }); r.end(d); });
}).listen(8792);
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, userAgent: UA, locale: 'es-DO', timezoneId: 'America/Santo_Domingo' });
await ctx.addInitScript(() => { if (window !== window.top) { try { Object.defineProperty(navigator, 'standalone', { get: () => !!window.top.__SA }); } catch (e) {} } });
await ctx.route('**/fios.manueljllanos999.workers.dev/**', async (r) => {
  const u = r.request().url(); const J = (o) => r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(o) });
  if (u.includes('/beta/link')) return J({ ok: 1, name: 'Ana', n: 4 }); if (u.includes('/beta/status')) return J({ open: true, spots_left: 21 }); if (u.includes('/beta/')) return J({ ok: 1 });
  await new Promise((z) => setTimeout(z, 1300)); return J({ reply: FIA_REPLY, expression: 'happy', actions: [] });
});
const page = await ctx.newPage(); page.on('pageerror', (e) => console.log('PAGEERR', e.message));
await page.goto('http://localhost:8792/__/telefono.html');

const fr = () => page.frames().find((f) => f !== page.mainFrame());
const wait = (ms) => page.waitForTimeout(ms);
const loc = (s) => fr().locator(s).first();
const js = (fn, a) => fr().evaluate(fn, a);
async function load(url, sa) { await page.evaluate((sa) => { window.__SA = sa; }, !!sa); await page.evaluate((u) => new Promise((r) => { const f = document.getElementById('fr'); f.onload = r; f.src = u; }), url); await wait(700); }
async function fresh(sa) { await load(APP, sa); await js(() => { localStorage.clear(); sessionStorage.clear(); }); await load(APP, sa); }
async function rect(s) { const l = typeof s === 'string' ? loc(s) : s; await l.waitFor({ state: 'attached', timeout: 8000 });
  await l.evaluate((e) => { const r = e.getBoundingClientRect(); if (r.top < 70 || r.bottom > 790) e.scrollIntoView({ block: 'center', behavior: 'smooth' }); });
  await wait(60); return l.evaluate((e) => { const r = e.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; }); }
async function needScroll(l) { return l.evaluate((e) => { const r = e.getBoundingClientRect(); return r.top < 70 || r.bottom > 790; }); }
// toque visible + clic real
async function tap(s, after = 250) { const l = typeof s === 'string' ? loc(s) : s; await l.waitFor({ state: 'attached', timeout: 8000 });
  if (await needScroll(l)) { await l.evaluate((e) => e.scrollIntoView({ block: 'center', behavior: 'smooth' })); await wait(450); }
  const r = await l.evaluate((e) => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; });
  await page.evaluate((p) => tapAt(p[0], p[1]), r); await wait(170); await l.evaluate((e) => { e.focus && e.focus(); e.click(); }); await wait(after); }
// resaltar sin tocar
async function hl(s, ms = 1400) { const r = await rect(s); await page.evaluate((r) => hlRect(r), r); if (ms) { setTimeout(() => page.evaluate(() => hlRect(null)).catch(() => {}), ms); } }
async function type(s, txt, d = 38) { const l = loc(s); await tap(l, 80);
  for (const ch of txt) { await l.evaluate((e, ch) => { e.value += ch; e.dispatchEvent(new Event('input', { bubbles: true })); }, ch); await wait(d); }
  await l.evaluate((e) => e.dispatchEvent(new Event('change', { bubbles: true }))); await wait(120); }
async function sel(s, v) { await tap(s, 100); await loc(s).evaluate((e, v) => { e.value = v; e.dispatchEvent(new Event('change', { bubbles: true })); }, v); await wait(200); }
const scroll = async (y, ms = 700) => { await js((y) => (document.scrollingElement || document.body).scrollBy({ top: y, behavior: 'smooth' }), y); await wait(ms); };

// ------------------------------------------------------------- grabación (CDP screencast)
const cdp = await ctx.newCDPSession(page); let frames = null, rawDir = null, nraw = 0;
cdp.on('Page.screencastFrame', async (f) => {
  if (frames) { const fn = path.join(rawDir, String(nraw++).padStart(5, '0') + '.jpg'); fs.writeFileSync(fn, Buffer.from(f.data, 'base64')); frames.push([fn, f.metadata.timestamp]); }
  try { await cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }); } catch (e) {}
});
let SC = null, T0 = 0, late = [];
const now = () => Date.now() / 1000 - T0;
async function until(t, what) { const d = t - now(); if (d > 0) await wait(d * 1000); else if (d < -0.12) late.push(`${what} ${(-d).toFixed(2)}s tarde`); }
const at = (ref, off = 0) => until(timeOf(SC, ref, off), ref);
async function rec(id) {
  SC = TL.scenes.find((s) => s.id === id); late = [];
  rawDir = path.join(OUT, 'rec', id); fs.rmSync(rawDir, { recursive: true, force: true }); fs.mkdirSync(rawDir, { recursive: true });
  frames = []; nraw = 0;
  await page.evaluate(() => { document.body.style.transform = 'translateZ(0)'; });
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 90, maxWidth: 780, maxHeight: 1688, everyNthFrame: 1 });
  T0 = Date.now() / 1000;
}
async function stop() {
  await until(SC.dur, 'fin'); await cdp.send('Page.stopScreencast'); const fr0 = frames; frames = null;
  const dir = path.join(OUT, 'app', SC.id); fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  const N = Math.round(SC.dur * FPS); let k = 0;
  for (let n = 0; n < N; n++) { const t = T0 + n / FPS; while (k + 1 < fr0.length && fr0[k + 1][1] <= t) k++; fs.linkSync(fr0[k][0], path.join(dir, String(n).padStart(5, '0') + '.jpg')); }
  console.log('ESCENA', SC.id, N + ' cuadros', fr0.length + ' capturas', late.length ? 'TARDE: ' + late.join(', ') : 'a tiempo');
}

const only = process.argv[2] ? process.argv[2].split(',') : null;
const want = (id) => !only || only.includes(id);
try {
  /* 01 · solicitud (Android y iPhone empiezan igual) */
  await load('http://localhost:8792/beta.html');
  if (want('01-solicitud')) {
    await rec('01-solicitud');
    await at('enlace'); await scroll(260, 600); await scroll(-260, 500);
    await at('Quiero', -0.15); await tap('#go', 300);
    await at('datos'); for (const [s, v] of [['#fn', 'Ana Pérez'], ['#fe', 'ana@correo.com'], ['#fp', '809 555 1234'], ['#fc', 'Santo Domingo'], ['#fd', 'Samsung A54'], ['#fw', 'Organizar mejor mi dinero']]) await type(s, v, 22);
    await at('Continuar', -0.15); await tap('#nx', 300);
    await at('Léelo'); await js(async () => { const a = document.getElementById('ag'); for (let i = 0; i < 5; i++) { a.scrollBy({ top: a.scrollHeight / 4, behavior: 'smooth' }); await new Promise((z) => setTimeout(z, 330)); } a.dispatchEvent(new Event('scroll')); });
    await at('marca'); for (let k = 1; k <= 6; k++) { const l = loc('#c' + k); if (await l.count()) await tap(l, 60); }
    await at('escribe'); await type('#ty', 'Ana Pérez', 40);
    await at('firma'); await rect('#sig');
    await js(async () => { const c = document.getElementById('sig'), r = c.getBoundingClientRect(), ev = (t, x, y) => c.dispatchEvent(new PointerEvent(t, { bubbles: true, clientX: r.left + x * r.width, clientY: r.top + y * r.height, pointerId: 1, pointerType: 'touch', isPrimary: true, buttons: 1 }));
      const pts = []; for (let i = 0; i <= 50; i++) { const t = i / 50; pts.push([0.12 + 0.76 * t, 0.55 + 0.22 * Math.sin(t * Math.PI * 5) * (1 - t * 0.4) - 0.1 * t]); }
      ev('pointerdown', pts[0][0], pts[0][1]); for (const p of pts) { ev('pointermove', p[0], p[1]); await new Promise((z) => setTimeout(z, 18)); } ev('pointerup', pts[50][0], pts[50][1]); });
    await at('Firmar', -0.15); await tap('text=Firmar y enviar solicitud', 300);
    await stop();
  }
  /* 02 · Android: pasos (las pantallas del sistema cambian según la marca) */
  if (want('02-android')) {
    await load('http://localhost:8792/__/pasos.html'); await rec('02-android');
    await at('mensaje'); await js(() => msg());
    await at('abre'); await js(() => step(0));
    await at('Descargar', -0.15); await tap(fr().locator('.cd').nth(1).locator('.btn'), 0); await js(() => step(1));
    await at('Instalar', -0.15); await tap(fr().locator('.cd').nth(2).locator('.btn'), 0); await js(() => step(2));
    await at('permite'); await js(() => step(3));
    await stop();
  }
  /* 03 · iPhone: la guía real que muestra la app en Safari */
  if (want('03-iphone')) {
    await fresh(false); await rec('03-iphone');
    const step = (i) => fr().locator('#iosg li').nth(i);
    if (!(await fr().locator('#iosg li').count())) console.log('AVISO: no veo la guía de iPhone');
    await at('Safari.', -0.3); await hl(fr().locator('#iosg h1'), 1300);
    await at('Compartir,', -0.2); await hl(step(0), 1300);
    await at('Agregar', -0.2); await hl(step(1), 1300);
    await at('Agregar#2', -0.2); await hl(step(2), 1500);
    await at('ícono,', -0.2); await hl(fr().locator('#iosg li').nth(2).locator('xpath=../following-sibling::div[1]'), 2000);
    await stop();
  }
  /* 04 · entrar con el ID */
  await fresh(true);
  if (want('04-id')) {
    await rec('04-id');
    await at('escribe'); await type('#gid', 'FND-ABC234', 45);
    await at('Marca'); for (const c of ['#c1', '#c2', '#c3']) await tap(c, 90);
    await at('Continuar', -0.15); await tap('text=Continuar', 200);
    await stop();
  } else { await type('#gid', 'FND-ABC234', 1); for (const c of ['#c1', '#c2', '#c3']) await tap(c, 20); await tap('text=Continuar', 1500); }
  /* 05 · registro */
  if (want('05-registro')) {
    await rec('05-registro');
    await at('Registrarme', -0.15); await tap('text=Registrarme', 200);
    await at('Cuenta', -0.15); await tap('text=Cuenta Personal', 200);
    await at('moneda'); await tap('text=DOP', 250); await tap('button.btn >> text=Continuar', 200);
    await at('recibes'); await type('#inc0', '45000', 70);
    await at('Luego', -0.4); await tap('button.btn >> text=Continuar', 200);
    await at('deudas,'); await type('#debt', '15000', 60); await tap('button.btn >> text=Continuar', 200);
    await at('esencial,'); await loc('#ess').evaluate((e) => { e.value = ''; }); await type('#ess', '25000', 60); await tap('text=6 Meses', 200);
    await at('nunca'); await tap('text=Comenzar a usar Fi.OS', 200);
    await at('usuario'); await type('#us', 'ana', 60); await type('#em', 'ana@correo.com', 25); await type('#pw', 'Fundadora2026!', 30);
    await at('Crear', -0.15); await tap('text=Crear cuenta y entrar', 100);
    await stop();
  }
  /* 06 · ¿ya cobraste? */
  if (want('06-cobro')) {
    await rec('06-cobro');
    await at('sí,', -0.1); await tap('text=Sí, sumarlo a mi efectivo', 200);
    await stop();
  }
  /* 07 · inicio compacto */
  if (want('07-inicio')) {
    await js(() => window.scrollTo(0, 0)); await rec('07-inicio');
    await at('patrimonio,'); await hl('.hero .big', 0);
    await at('salud'); await hl('.hero .hsr', 0);
    await at('saldos.'); await hl('.hero .mini', 1200);
    await at('cuatro'); await hl('.qa', 0);
    const Q = ['Depositar,', 'Tarjeta,', 'Ahorrar', 'Mover.'];
    for (const w of Q) { await at(w, -0.1); await hl(fr().locator('.qa button').nth(Q.indexOf(w)), w === 'Mover.' ? 1300 : 0); }
    await at('línea'); await hl('.tip', 2200);
    await stop();
  }
  /* 08 · tarjeta rápida deslizando */
  if (want('08-tarjeta')) {
    await rec('08-tarjeta');
    await at('Desliza', 0); await page.evaluate(() => swipe(195, 26, 195, 420, 650)); await js(() => qcOpen());
    await at('pagar,', -0.1); await hl('.qc .qa button:nth-child(1)', 0);
    await at('detalles', -0.1); await hl('.qc .qa button:nth-child(2)', 0);
    await at('bloquearla.', -0.1); await hl('.qc .qa button:nth-child(3)', 1100);
    await at('desliza#2', 0); await page.evaluate(() => swipe(195, 640, 195, 150, 600)); await js(() => qcClose());
    await stop();
  }
  /* 09 · gastos fijos */
  if (want('09-gastos')) {
    await rec('09-gastos');
    await at('Cuentas', -0.15); await tap('#nav button:nth-child(2)', 200);
    await at('Efectivo.', -0.15); await tap('text=Efectivo', 400); await scroll(420, 500);
    await at('Añadir', -0.15); await tap('text=+ Añadir gasto fijo', 300);
    await at('nombre,'); await type('#dn', 'Alquiler', 45); await type('#a', '18000', 70); await type('#ddy', '30', 90); await tap('button.btn >> text=Confirmar', 500);
    await at('dos', -0.3); await tap('text=+ Añadir gasto fijo', 300); await type('#dn', 'Préstamo carro', 30);
    await at('Quincenal', -0.15); await sel('#dfq', 'q'); await type('#a', '6500', 60);
    await at('fechas.', -0.6); await sel('#dq1', '15'); await sel('#dq2', '30'); await tap('button.btn >> text=Confirmar', 300);
    await stop();
  }
  /* 10 · preguntarle a Fia */
  if (want('10-fia')) {
    await js(() => { V = 'home'; HS = []; render(); window.scrollTo(0, 0); }); await wait(300);
    await rec('10-fia');
    await at('Más', -0.15); await tap('#nav button:nth-child(4)', 200);
    await at('Fia.', -0.25); await tap(fr().locator('button, .card, a').filter({ hasText: /^\s*Fia\s*›?\s*$/ }).first(), 300);
    await at('Escríbeme'); await type('#qi', '¿Cómo puedo ahorrar más este mes?', 28); await tap('button.snd', 100);
    await stop();
  }
  /* 11 · misiones y reportes */
  if (want('11-misiones')) {
    await js(() => { V = 'more'; HS = []; render(); window.scrollTo(0, 0); }); await wait(300);
    await rec('11-misiones');
    await at('Misiones', -0.25); await tap(fr().locator('button, .card, a').filter({ hasText: /^\s*Misiones\s*›?\s*$/ }).first(), 300);
    await at('retos'); await scroll(380, 700);
    await at('Reportar', -0.15); await tap('#bugb', 300);
    await at('cuéntanos'); await sel('#bgt', 'confusion'); await type('#bgc', 'No entendí cómo marcar un gasto como pagado', 16);
    await at('envíalo.', -0.1); await tap('text=Enviar reporte', 200);
    await stop();
  }
} catch (e) { console.log('ERR', e.message.split('\n')[0]); await page.screenshot({ path: path.join(OUT, 'grabar_error.png') }); }
await b.close(); srv.close();
