// Llamada a Gemini con cascada de modelos gratuitos. Sirve igual en el Worker y en Node.
import { formatoEnTexto } from './esquema.js';

// Si un modelo está saturado (503), limitado (429), falla (5xx), tarda demasiado o devuelve
// algo que no es JSON, se pasa al SIGUIENTE en este orden exacto:
export const MODELOS_GRATIS = [
  { label: 'Gemini 3.5 Flash-Lite', ids: ['gemini-3.5-flash-lite'], rx: /gemini-3\.5-flash-lite/ },
  { label: 'Gemma 4 (31B)', ids: ['gemma-4-31b-it', 'gemma-4-31b'], rx: /gemma-4-31b/ },
  { label: 'Gemini 3.1 Flash-Lite', ids: ['gemini-3.1-flash-lite', 'gemini-3.1-flash-lite-preview'], rx: /gemini-3\.1-flash-lite/ },
  { label: 'Gemini 3.8 Flash', ids: ['gemini-3.8-flash'], rx: /gemini-3\.8-flash(?!-lite)/ },
  { label: 'Gemini 4 Hydrogen', ids: ['gemini-4-hydrogen'], rx: /gemini-4-hydrogen/ },
];

const API = 'https://generativelanguage.googleapis.com/v1beta/';
const norm = (x) => String(x || '').toLowerCase().replace(/^models\//, '').replace(/[\s_()]+/g, '-').replace(/-+/g, '-');
let cacheModelos = null;

// Traduce cada nombre comercial al ID técnico que publica Google para tu clave (igual que worker.js).
export async function resolverModelos(key, lista = MODELOS_GRATIS, fetchImpl = fetch) {
  if (!cacheModelos || Date.now() - cacheModelos.t > 6 * 3600e3) {
    try {
      const r = await fetchImpl(API + 'models?pageSize=1000', { headers: { 'x-goog-api-key': key }, signal: AbortSignal.timeout(8000) });
      if (r.ok) {
        const m = ((await r.json()).models || [])
          .filter((x) => (x.supportedGenerationMethods || []).includes('generateContent'))
          .map((x) => ({ id: String(x.name || '').replace(/^models\//, ''), dn: norm(x.displayName) }));
        cacheModelos = { t: Date.now(), m };
      }
    } catch { /* sin lista: se usan los IDs previstos */ }
  }
  const disponibles = cacheModelos?.m;
  const malos = /(tts|image|audio|live|embed|robotics|computer-use)/;
  return lista.map((w) => {
    if (!disponibles?.length) return { label: w.label, id: w.ids[0] };
    const exacto = w.ids.find((i) => disponibles.some((m) => m.id === i));
    if (exacto) return { label: w.label, id: exacto };
    const c = disponibles.filter((m) => (w.rx.test(m.id) || w.rx.test(m.dn)) && !malos.test(m.id))
      .sort((a, b) => (/preview|exp/.test(a.id) ? 1 : 0) - (/preview|exp/.test(b.id) ? 1 : 0) || b.id.localeCompare(a.id));
    return { label: w.label, id: c[0]?.id ?? w.ids[0] };
  });
}

const detalleDe = async (r) => String((await r.text?.().catch(() => '')) ?? '').replace(/\s+/g, ' ').slice(0, 240);

export function extraer(texto) {
  try { return JSON.parse(texto); } catch { /* sigue */ }
  const a = texto.indexOf('{'), b = texto.lastIndexOf('}');
  if (a < 0 || b < a) return null;
  try { return JSON.parse(texto.slice(a, b + 1)); } catch { return null; }
}

/**
 * Devuelve { salida, modelo, label, intentos } o { error, intentos }.
 * - Gemma no acepta systemInstruction ni modo JSON: se le une el prompt al mensaje y
 *   la validación queda en nuestras guardas (igual que con cualquier modelo).
 * - Si un modelo rechaza el esquema (400), se reintenta ese mismo modelo sin esquema.
 * - Sin esquema nativo, el formato va escrito al final de las instrucciones.
 * - Si todos fallan, se espera un poco y se da otra vuelta completa (rondas).
 */
export async function generarJSON({ key, sys, user, schema, modelos, rondas = 2, esperaMs = 3000,
                                    timeoutMs = 25000, temperatura = 0, fetchImpl = fetch, adjuntos = [] }) {
  let lista = modelos ?? await resolverModelos(key, MODELOS_GRATIS, fetchImpl);
  // Audio/imagen: solo modelos Gemini (Gemma no garantiza entrada de audio)
  if (adjuntos.length) lista = lista.filter((m) => !/^gemma/.test(m.id));
  const media = adjuntos.map((a) => ({ inline_data: { mime_type: a.mime, data: a.base64 } }));
  const intentos = [], porEscrito = sys + formatoEnTexto(schema);
  for (let ronda = 0; ronda < rondas; ronda++) {
    if (ronda > 0) await new Promise((r) => setTimeout(r, esperaMs));
    for (const m of lista) {
      const gemma = /^gemma/.test(m.id);
      for (const conEsquema of gemma || !schema ? [false] : [true, false]) {
        const body = {
          contents: [{ role: 'user', parts: [{ text: gemma ? porEscrito + '\n\n---\n\n' + user : user }, ...media] }],
          generationConfig: { temperature: temperatura },
        };
        if (!gemma) {
          body.systemInstruction = { parts: [{ text: conEsquema ? sys : porEscrito }] };
          body.generationConfig.responseMimeType = 'application/json';
          if (conEsquema) body.generationConfig.responseJsonSchema = schema;
        }
        let estado;
        try {
          const r = await fetchImpl(`${API}models/${m.id}:generateContent`, {
            method: 'POST', headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key },
            body: JSON.stringify(body), signal: AbortSignal.timeout(timeoutMs) });
          if (!r.ok) {
            estado = 'http_' + r.status;
            intentos.push({ modelo: m.id, error: estado, conEsquema, ...(r.status === 400 ? { detalle: await detalleDe(r) } : {}) });
            if (r.status === 400 && conEsquema) continue;           // mismo modelo, sin esquema
            if (r.status === 401 || r.status === 403) return { error: 'clave_invalida', intentos };
            break;                                                   // siguiente modelo (503, 429, 404…)
          }
          const j = await r.json();
          const t = (j.candidates?.[0]?.content?.parts ?? []).filter((p) => !p.thought).map((p) => p.text ?? '').join('');
          const salida = extraer(t);
          if (!salida) { intentos.push({ modelo: m.id, error: 'no_es_json', conEsquema }); break; }
          intentos.push({ modelo: m.id, ok: true, conEsquema });
          return { salida, modelo: m.id, label: m.label, conEsquema, intentos };
        } catch (e) {
          intentos.push({ modelo: m.id, error: e?.name === 'TimeoutError' ? 'timeout' : 'red', conEsquema });
          break;
        }
      }
    }
  }
  return { error: 'todos_los_modelos_fallaron', intentos };
}

/**
 * Búsqueda en internet (Google Search dentro de Gemini) para un negocio que NO está en nuestra base.
 * El modo JSON no se combina con la búsqueda: se pide el JSON en el texto y se extrae.
 * Devuelve { salida, modelo, fuentes } o { error }.
 */
export async function buscarEnWeb({ key, sys, user, modelos, timeoutMs = 20000, fetchImpl = fetch }) {
  const lista = (modelos ?? await resolverModelos(key, MODELOS_GRATIS, fetchImpl)).filter((m) => !/^gemma/.test(m.id));
  const intentos = [];
  for (const m of lista) {
    try {
      const r = await fetchImpl(`${API}models/${m.id}:generateContent`, {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'x-goog-api-key': key },
        body: JSON.stringify({ contents: [{ role: 'user', parts: [{ text: user }] }], systemInstruction: { parts: [{ text: sys }] },
          tools: [{ google_search: {} }], generationConfig: { temperature: 0 } }),
        signal: AbortSignal.timeout(timeoutMs) });
      if (!r.ok) {
        intentos.push({ modelo: m.id, error: 'http_' + r.status, detalle: await detalleDe(r) });
        if (r.status === 401 || r.status === 403) return { error: 'clave_invalida', intentos };
        continue;
      }
      const j = await r.json();
      const c = j.candidates?.[0];
      const t = (c?.content?.parts ?? []).filter((p) => !p.thought).map((p) => p.text ?? '').join('');
      const salida = extraer(t);
      if (!salida) { intentos.push({ modelo: m.id, error: 'no_es_json' }); continue; }
      const fuentes = (c?.groundingMetadata?.groundingChunks ?? []).map((g) => g.web?.title).filter(Boolean).slice(0, 5);
      return { salida, modelo: m.id, fuentes, buscado: !!c?.groundingMetadata?.webSearchQueries?.length, intentos };
    } catch (e) {
      intentos.push({ modelo: m.id, error: e?.name === 'TimeoutError' ? 'timeout' : 'red' });
    }
  }
  return { error: 'todos_los_modelos_fallaron', intentos };
}
