// Página de demostración: Fia en 3D en tiempo real con botones de gestos, caras y habla.
import { createFia, GESTURES, EXPRESSIONS, STANCES, OUTFITS } from './avatar.js';

const $ = (s) => document.querySelector(s);
const params = new URLSearchParams(location.search);

const LABELS = {
  wave: 'Saludar', explain: 'Explicar', point: 'Señalar', think: 'Pensar', surprise: 'Sorpresa',
  cheer: 'Celebrar', heart: 'Mano al pecho', peace: 'Paz ✌️', summer: 'Pose de playa', selfie: 'Selfie',
  base: 'De pie', relax: 'Relajada', relaxR: 'Relajada (otro lado)', crossed: 'Pierna cruzada', tiptoe: 'De puntillas',
  kickback: 'Pie atrás', lean: 'Inclinada', crouch: 'Agachada', sit: 'Sentada',
  neutral: 'Normal', happy: 'Feliz', wink: 'Guiño', concern: 'Preocupada',
};

async function boot() {
  const bar = $('#load i'), start = params.get('ropa') === 'playa' ? 'beach' : window.FIA_START; // FIA_START = 'beach': empieza en la playa (opcional)
  const fia = await createFia($('#c'), {
    base: './', models: window.FIA_MODELS || { uniform: window.FIA_MODEL }, // otras direcciones para los modelos (opcional)
    outfit: OUTFITS[start] ? start : 'uniform', scene: start === 'beach' ? 'beach' : 'studio',
    onProgress: (f) => (bar.style.width = Math.round(f * 100) + '%'),
    // ?fijo: sin ajuste automático de calidad (para capturas y pruebas)
    stage: { adaptive: !params.has('fijo'), shot: params.get('plano') === 'busto' ? 'bust' : 'full' },
  });
  window.fia = fia;
  $('#load').remove();
  // Fia se encuadra en el espacio que dejan libre los botones
  const ui = $('#ui');
  const fit = () => fia.stage.setInsets({ top: 36, bottom: ui.offsetHeight * 0.85 });
  new ResizeObserver(fit).observe(ui); fit();
  // un dedo gira la cámara, dos dedos acercan y desplazan
  fia.stage.enableOrbit(() => fia.vrm.scene.position);
  // doble toque: vuelve al encuadre de frente; si ya está, cuerpo entero <-> medio cuerpo
  $('#c').addEventListener('dblclick', () => fia.stage.orbit.on ? fia.stage.resetCamera() : fia.stage.setShot(fia.stage.shot === 'full' ? 'bust' : 'full'));

  // ropa y fondo: cada conjunto trae su escenario; el fondo también se elige aparte
  const looks = {}, mark = () => { for (const [k, b] of Object.entries(looks)) b.classList.toggle('on', k === 'o_' + fia.outfit || k === 's_' + fia.stage.sceneName); document.body.classList.toggle('beach', fia.stage.sceneName === 'beach'); };
  const wear = async (k, scene) => {
    const b = looks['o_' + k], t = b.textContent; b.disabled = true;
    try { await fia.setOutfit(k, (f) => (b.textContent = `Cargando ${Math.round(f * 100)} %`)); fia.setScene(scene); } catch (err) { console.error(err); b.textContent = 'Sin conexión, toca otra vez'; await sleep(1800); } finally { b.disabled = false; b.textContent = t; mark(); }
  };
  const look = (k, t, f) => $('#looks').append((looks[k] = btn(t, f)));
  look('o_uniform', 'Uniforme', () => wear('uniform', 'studio')); look('o_beach', 'Ropa de playa', () => wear('beach', 'beach'));
  look('s_studio', 'Fondo: estudio', () => { fia.setScene('studio'); mark(); }); look('s_beach', 'Fondo: playa', () => { fia.setScene('beach'); mark(); }); mark();

  const g = $('#gestures'), e = $('#faces');
  for (const k of Object.keys(GESTURES)) g.append(btn(LABELS[k] || k, () => fia.play(k)));
  for (const k of Object.keys(EXPRESSIONS)) e.append(btn(LABELS[k] || k, () => fia.setExpression(k)));
  for (const k of Object.keys(STANCES)) $('#stances').append(btn(LABELS[k] || k, () => fia.stance(k)));
  const F = { x: 0, z: 1 };
  for (const [t, f] of [
    ['Caminar en el sitio', () => fia.move({ ...F, inPlace: true })], ['Correr en el sitio', () => fia.move({ ...F, inPlace: true, run: true })],
    ['Parar', () => fia.stop()], ['Dar una vuelta', () => fia.spin(1)], ['Media vuelta', () => fia.anim.body.turn(180)],
    ['Saltar', () => fia.jump()], ['Saltar y celebrar', () => { fia.jump(); fia.play('cheer'); }], ['Pasitos', () => fia.dance(6)], ['Volver al centro', () => fia.home()],
  ]) $('#moves').append(btn(t, f));
  for (const [t, f] of [['Cuerpo entero', null], ['Cara', 'face'], ['Medio cuerpo', 'bust'], ['Piernas', 'legs'], ['Zapatos', 'shoes']]) $('#views').append(btn(t, () => fia.focus(f)));
  for (const [t, d] of [['Frente', 0], ['3/4', 40], ['Lado derecho', 90], ['Espalda', 180], ['Lado izquierdo', -90]]) $('#views').append(btn(t, () => fia.stage.viewFrom(d)));
  const tabs = [...document.querySelectorAll('#tabs button')];
  const tab = (id) => { for (const b of tabs) b.classList.toggle('on', b.dataset.t === id); for (const r of document.querySelectorAll('.opts')) r.hidden = r.id !== id; $('#joy').hidden = id !== 'moves'; };
  for (const b of tabs) b.onclick = () => tab(b.dataset.t);
  tab('looks'); joystick($('#joy'), fia);
  $('#say').addEventListener('submit', (ev) => {
    ev.preventDefault(); const t = $('#txt').value.trim(); if (t) { fia.play('explain'); fia.say(t); }
  });
  $('#perf').addEventListener('click', () => $('#stats').classList.toggle('on'));
  setInterval(() => {
    const s = fia.stats();
    $('#stats').textContent = `${s.fps} FPS · ${s.drawCalls} draw calls · ${(s.triangles / 1000).toFixed(0)}k triángulos · resolución x${s.pixelRatio}${s.bloom ? '' : ' · sin bloom'}`;
  }, 500);

  if (params.has('demo')) demo(fia);
  else { await sleep(400); fia.play('wave'); fia.say('¡Hola! Soy Fia, tu asistente de Fi.OS.'); }
}

async function demo(fia) {
  // guion de demostración (sirve también para grabar video)
  await sleep(500);
  fia.play('wave'); await fia.say('¡Hola! Soy Fia.');
  await sleep(300); fia.play('explain', { face: 'happy' }); await fia.say('Te ayudo a ordenar tus finanzas.');
  fia.play('point', { face: 'neutral' }); await fia.say('Mira tus cuentas aquí.'); await sleep(900);
  fia.play('think'); await sleep(2600);
  fia.play('surprise'); await fia.say('¡Oh!'); await sleep(800);
  fia.play('cheer'); await fia.say('¡Lo lograste!'); await sleep(600);
  fia.play('heart'); await fia.say('Siempre estoy contigo.'); await sleep(500);
  fia.play('peace'); await sleep(2600);
  window.demoDone = true;
}

/** Palanca: Fia va hacia donde se empuja, visto desde la cámara; a fondo, corre. */
function joystick(el, fia) {
  const k = el.firstElementChild; let id = null;
  const set = (e) => {
    const r = el.getBoundingClientRect(), R = r.width / 2; let x = (e.clientX - r.left - R) / R, y = (e.clientY - r.top - R) / R; const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; }
    k.style.transform = `translate(${x * R * 0.6}px,${y * R * 0.6}px)`;
    if (l < 0.25) return fia.stop();
    const o = fia.stage.orbit, a = o && o.on ? o.yaw : 0; fia.move({ x: x * Math.cos(a) + y * Math.sin(a), z: y * Math.cos(a) - x * Math.sin(a), run: l > 0.92 });
  };
  const end = (e) => { if (e.pointerId !== id) return; id = null; k.style.transform = ''; fia.stop(); };
  el.addEventListener('pointerdown', (e) => { id = e.pointerId; try { el.setPointerCapture(id); } catch {} set(e); });
  el.addEventListener('pointermove', (e) => { if (e.pointerId === id) set(e); });
  el.addEventListener('pointerup', end); el.addEventListener('pointercancel', end);
}

function btn(label, fn) { const b = document.createElement('button'); b.textContent = label; b.onclick = fn; return b; }
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

boot().catch((err) => { console.error(err); $('#load').textContent = 'No se pudo cargar a Fia: ' + err.message; });
