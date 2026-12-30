// Adaptador LLM: Gemini con cascada de modelos gratuitos y, si TODOS fallan (p.ej. Google saturado con 503),
// Claude Haiku como respaldo (texto e imágenes: el audio sigue siendo de Gemini). En pruebas se reemplaza por uno
// simulado con la misma interfaz: json({agente, user, adjuntos}) → {salida, modelo, label, version, ms} | {error, version}
import Anthropic from '@anthropic-ai/sdk';
import { jsonSchemaOutputFormat } from '@anthropic-ai/sdk/helpers/json-schema';
import { PROMPTS, ESQUEMAS } from './prompts.js';
import { buscarEnWeb, extraer, generarJSON, resolverModelos } from '../../ia/lib/gemini.js';
import { acomodar, formatoEnTexto, paraModelo } from '../../ia/lib/esquema.js';

export const MODELO_CLAUDE = 'claude-haiku-5-5';

// Una llamada a Claude Haiku que devuelve el JSON del agente. Primero con salida estructurada (el esquema);
// si el API no acepta el esquema (400), sin él y se extrae el JSON del texto. Las guardas validan igual después.
export async function claudeJSON({ cliente, sys, user, schema, adjuntos = [] }) {
  const contenido = adjuntos.length ? [...adjuntos.map((a) => ({ type: 'image', source: { type: 'base64', media_type: a.mime, data: a.base64 } })), { type: 'text', text: user }] : user;
  const intentos = [];
  for (const conEsquema of schema ? [true, false] : [false]) {
    try {
      const pedido = {
        model: MODELO_CLAUDE, max_tokens: 8000,
        system: conEsquema ? sys : sys + formatoEnTexto(schema),
        messages: [{ role: 'user', content: contenido }],
        output_config: { effort: 'low', ...(conEsquema ? { format: jsonSchemaOutputFormat(schema) } : {}) },
      };
      const r = conEsquema ? await cliente.messages.parse(pedido) : await cliente.messages.create(pedido);
      if (r.stop_reason === 'refusal' || r.stop_reason === 'max_tokens') {
        intentos.push({ modelo: MODELO_CLAUDE, error: r.stop_reason, conEsquema });
        return { error: 'claude_' + r.stop_reason, intentos };
      }
      const texto = r.content.filter((b) => b.type === 'text').map((b) => b.text).join('');
      const salida = conEsquema ? (r.parsed_output ?? extraer(texto)) : extraer(texto);
      if (!salida) { intentos.push({ modelo: MODELO_CLAUDE, error: 'no_es_json', conEsquema }); continue; }
      intentos.push({ modelo: MODELO_CLAUDE, ok: true, conEsquema });
      return { salida, modelo: MODELO_CLAUDE, label: 'Claude Haiku 5.5', conEsquema, intentos };
    } catch (e) {
      const estado = e instanceof Anthropic.BadRequestError ? 'http_400'
        : e instanceof Anthropic.AuthenticationError || e instanceof Anthropic.PermissionDeniedError ? 'clave_invalida'
        : e instanceof Anthropic.RateLimitError ? 'http_429'
        : e instanceof Anthropic.APIConnectionTimeoutError ? 'timeout'
        : e instanceof Anthropic.APIError ? 'http_' + (e.status ?? 'error')
        : 'red';
      intentos.push({ modelo: MODELO_CLAUDE, error: estado, conEsquema });
      if (estado === 'http_400' && conEsquema) continue;   // mismo modelo, sin esquema
      return { error: 'claude_' + estado, intentos };
    }
  }
  return { error: 'claude_no_es_json', intentos };
}

export function crearLlmGemini({ key, claudeKey, claudeCliente, fetchImpl = fetch, esperaMs }) {
  let modelos = null;
  const claude = claudeCliente ?? (claudeKey ? new Anthropic({ apiKey: claudeKey, maxRetries: 1, timeout: 25_000 }) : null);
  const acomodada = (r, p) => (r.salida ? { ...r, salida: acomodar(ESQUEMAS[p.esquema], r.salida) } : r);
  return {
    async json({ agente, user, adjuntos = [] }) {
      const p = PROMPTS[agente];
      if (!p) throw new Error('agente desconocido: ' + agente);
      modelos ??= await resolverModelos(key, undefined, fetchImpl);
      const t0 = Date.now();
      const schema = paraModelo(ESQUEMAS[p.esquema]);
      // Con respaldo: una vuelta por los Gemini, luego Claude; si también falla, otra vuelta por Gemini
      let r = await generarJSON({ key, sys: p.texto, user, schema, modelos, adjuntos, fetchImpl, esperaMs, rondas: claude ? 1 : 2 });
      if (r.error && r.error !== 'clave_invalida' && claude && adjuntos.every((a) => a.mime.startsWith('image/'))) {
        const c = await claudeJSON({ cliente: claude, sys: p.texto, user, schema, adjuntos });
        if (!c.error) return { ...acomodada(c, p), intentos: [...r.intentos, ...c.intentos], version: p.version, ms: Date.now() - t0 };
        const r2 = await generarJSON({ key, sys: p.texto, user, schema, modelos, adjuntos, fetchImpl, rondas: 1 });
        r = { ...r2, intentos: [...r.intentos, ...c.intentos, ...(r2.intentos ?? [])] };
      }
      return { ...acomodada(r, p), version: p.version, ms: Date.now() - t0 };
    },
    // Búsqueda en internet (negocios que no están en la base). Mismo formato de respuesta.
    async web({ sys, user }) {
      modelos ??= await resolverModelos(key, undefined, fetchImpl);
      const t0 = Date.now();
      const r = await buscarEnWeb({ key, sys, user, modelos, fetchImpl });
      return { ...r, version: 'lugares.v1', ms: Date.now() - t0 };
    },
  };
}

export const esquemaDe = (agente) => ESQUEMAS[PROMPTS[agente].esquema];
export const versionDe = (agente) => PROMPTS[agente].version;
