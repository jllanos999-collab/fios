// Adaptador LLM: Gemini con cascada de modelos gratuitos. En pruebas se reemplaza por uno simulado
// con la misma interfaz: json({agente, user, adjuntos}) → {salida, modelo, label, version, ms} | {error, version}
import { PROMPTS, ESQUEMAS } from './prompts.js';
import { buscarEnWeb, generarJSON, resolverModelos } from '../../ia/lib/gemini.js';
import { paraModelo } from '../../ia/lib/esquema.js';

export function crearLlmGemini({ key, fetchImpl = fetch }) {
  let modelos = null;
  return {
    async json({ agente, user, adjuntos = [] }) {
      const p = PROMPTS[agente];
      if (!p) throw new Error('agente desconocido: ' + agente);
      modelos ??= await resolverModelos(key, undefined, fetchImpl);
      const t0 = Date.now();
      const r = await generarJSON({ key, sys: p.texto, user, schema: paraModelo(ESQUEMAS[p.esquema]), modelos, adjuntos, fetchImpl });
      return { ...r, version: p.version, ms: Date.now() - t0 };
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
