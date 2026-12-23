// Línea de tiempo del tutorial: une el guion, los tiempos de la voz (ElevenLabs) y el plan de cada escena.
// Todo lo demás (grabar la app, renderizar a Fia, montar el audio) usa estos mismos tiempos.
import fs from 'fs'; import path from 'path';
// FIOS_VIDEO elige el video: 'tutorial' (por defecto), 'actualizacion' o 'fundadores'. Cada uno tiene su guion, su voz y su plan.
export const VIDEO = process.env.FIOS_VIDEO || 'tutorial';
const HERE = path.join(path.dirname(new URL(import.meta.url).pathname), '..', VIDEO);
const { PLAN, FPS, SIN_SUBS = [] } = await import(path.join(HERE, 'plan.mjs'));
export const OUT = path.join(HERE, '..', 'out', VIDEO);

const norm = (w) => w.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9ñ]/g, '');

// palabras con su inicio y fin (segundos del audio) + si van resaltadas (*así* en el guion)
function words(sc, al) {
  const raw = sc.texto, hl = [];
  let clean = 0, on = false;
  for (const ch of raw) { if (ch === '*') { on = !on; continue; } hl[clean++] = on; }
  const C = al.characters, S = al.character_start_times_seconds, E = al.character_end_times_seconds;
  const out = []; let cur = null;
  for (let i = 0; i < C.length; i++) {
    if (/\s/.test(C[i])) { cur = null; continue; }
    if (!cur) { cur = { w: '', t0: S[i], t1: E[i], hl: false, i0: i }; out.push(cur); }
    cur.w += C[i]; cur.t1 = E[i]; if (hl[i]) cur.hl = true;
  }
  return out;
}

// 'toca#2' -> índice de la 2.ª palabra "toca"; '>' al final = justo después de esa palabra
export function findWord(ws, ref) {
  const [w, n = '1'] = ref.replace(/>$/, '').split('#');
  let k = 0;
  for (let i = 0; i < ws.length; i++) if (norm(ws[i].w) === norm(w) && ++k === +n) return i;
  throw new Error('Palabra no encontrada en el guion: ' + ref);
}

// subtítulos: frases cortas (hasta ~44 letras), cortadas en puntos y, si hace falta, en comas
function cues(ws) {
  const out = []; let cur = [];
  const len = (a) => a.reduce((s, x) => s + x.w.length + 1, 0);
  for (let i = 0; i < ws.length; i++) {
    cur.push(i);
    const w = ws[i].w, L = len(cur.map((j) => ws[j]));
    // no cortar dentro de un botón resaltado (*Quiero ser fundador*)
    const inHl = ws[i].hl && ws[i + 1] && ws[i + 1].hl && !/[.!?:,;]$/.test(w);
    const end = /[.!?:]$/.test(w) || (/[,;]$/.test(w) && L > 26) || (L > 44 && !inHl) || L > 60;
    if (end || i === ws.length - 1) { out.push(cur); cur = []; }
  }
  return out.map((ix) => ({ w: ix }));
}

export function build() {
  const G = JSON.parse(fs.readFileSync(path.join(HERE, 'guion.json'), 'utf8'));
  let T = 0; const scenes = [];
  for (const sc of G.escenas) {
    if (sc.partes) sc.texto = sc.partes.map((p) => p.t || p).join(' ');
    const P = PLAN[sc.id] || {};
    const vz = JSON.parse(fs.readFileSync(path.join(HERE, 'voz', sc.id + '.json'), 'utf8'));
    const ws = words(sc, vz.alignment);
    // pausas extra (holds): segundos de silencio después de ciertas palabras, para que la app alcance
    const holds = Object.entries(P.holds || {}).map(([ref, s]) => [findWord(ws, ref), s]).sort((a, b) => a[0] - b[0]);
    const lead = P.lead ?? 0.6, tail = P.tail ?? 0.9;
    const shift = (tAudio, wi) => lead + tAudio + holds.filter(([k]) => k < wi).reduce((s, [, x]) => s + x, 0);
    ws.forEach((w, i) => { w.v0 = shift(w.t0, i); w.v1 = shift(w.t1, i); });
    // letras con tiempos de video (para la boca de Fia)
    const al = vz.alignment, wOf = []; let wi = -1;
    al.characters.forEach((c, i) => { if (!/\s/.test(c) && (i === 0 || /\s/.test(al.characters[i - 1]))) wi++; wOf[i] = Math.max(0, wi); });
    const lip = {
      characters: al.characters,
      character_start_times_seconds: al.character_start_times_seconds.map((t, i) => shift(t, wOf[i]) - lead),
      character_end_times_seconds: al.character_end_times_seconds.map((t, i) => shift(t, wOf[i]) - lead),
    };
    const audioDur = al.character_end_times_seconds[al.character_end_times_seconds.length - 1];
    const speechEnd = shift(audioDur, ws.length);
    const dur = P.dur || Math.ceil((speechEnd + tail + (P.extra || 0)) * FPS) / FPS; // dur fija: para que el corte caiga en el pulso de la música
    const at = (ref, off = 0) => { const i = findWord(ws, ref); return (ref.endsWith('>') ? ws[i].v1 : ws[i].v0) + off; };
    const evs = (l) => (l || []).map(([ref, what, opt = {}]) => ({ t: typeof ref === 'number' ? ref : at(ref, opt.off || 0), what, opt })), fia = evs(P.fia);
    scenes.push({ id: sc.id, chip: sc.chip, titulo: sc.titulo, sub: sc.sub, nota: sc.nota, credito: sc.credito, mode: P.mode || 'demo', app: P.app !== false && P.mode !== 'host',
      start: T, dur, lead, holds: holds.map(([k, s]) => ({ afterAudio: ws[k].t1, next: ws[k + 1] ? ws[k + 1].t0 : null, sec: s })), words: ws, cues: cues(ws), lip, fia, fx: evs(P.fx), speechEnd });
    T += dur;
  }
  return { fps: FPS, video: VIDEO, total: T, sinSubs: SIN_SUBS, scenes };
}

// tiempo (segundos de la escena) de una palabra, para el director de la app
export function timeOf(scene, ref, off = 0) {
  const i = findWord(scene.words, ref); return (ref.endsWith('>') ? scene.words[i].v1 : scene.words[i].v0) + off;
}

if (process.argv[1] && process.argv[1].endsWith('linea.mjs')) {
  const tl = build(); fs.mkdirSync(OUT, { recursive: true });
  fs.writeFileSync(path.join(OUT, 'timeline.json'), JSON.stringify(tl));
  for (const s of tl.scenes) console.log(s.id.padEnd(14), 'inicio', s.start.toFixed(2).padStart(7), 'dura', s.dur.toFixed(2).padStart(6), s.mode);
  console.log('TOTAL', tl.total.toFixed(2), 's');
}
