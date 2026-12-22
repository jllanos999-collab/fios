// Empaqueta ia/prompts/*.md e ia/esquemas/*.json en src/prompts.js (el Worker no lee archivos).
// Se ejecuta en `npm test`, en el servidor local y antes de publicar.
import { readFileSync, writeFileSync, readdirSync } from 'node:fs';

const raiz = new URL('../../ia/', import.meta.url);
const leer = (p) => readFileSync(new URL(p, raiz), 'utf8');
const frente = (t) => {
  const m = t.match(/^---\n([\s\S]*?)\n---\s*/);
  const meta = Object.fromEntries((m?.[1] ?? '').split('\n').map((l) => l.split(':').map((x) => x.trim())).filter((x) => x[0]));
  return { meta, cuerpo: m ? t.slice(m[0].length) : t };
};

const PROMPTS = {};
for (const ag of ['cliente', 'repartidor', 'auditoria', 'foto', 'menu']) {
  const { meta, cuerpo } = frente(leer(`prompts/${ag}.md`));
  PROMPTS[ag] = { version: meta.version, esquema: meta.esquema.replace('.schema.json', ''), texto: cuerpo.trim() };
}
const audio = frente(leer('prompts/audio.md'));
const [, p1, p2] = audio.cuerpo.split(/^# Paso \d[^\n]*\n/m);
const sinUso = (t) => t.split(/^# Cómo se usan/m)[0].trim();
PROMPTS.audio_transcripcion = { version: audio.meta.version, esquema: 'audio_transcripcion', texto: sinUso(p1) };
PROMPTS.audio_verificacion = { version: audio.meta.version, esquema: 'audio_verificacion', texto: sinUso(p2) };

const ESQUEMAS = {};
for (const f of readdirSync(new URL('esquemas/', raiz))) ESQUEMAS[f.replace('.schema.json', '')] = JSON.parse(leer('esquemas/' + f));

writeFileSync(new URL('../src/prompts.js', import.meta.url),
  '// GENERADO por dev/generar-prompts.mjs desde ia/prompts e ia/esquemas. No editar a mano.\n' +
  `export const PROMPTS = ${JSON.stringify(PROMPTS, null, 1)};\n\nexport const ESQUEMAS = ${JSON.stringify(ESQUEMAS)};\n`);
console.log('prompts.js:', Object.entries(PROMPTS).map(([k, v]) => `${k}@${v.version}`).join(', '));
