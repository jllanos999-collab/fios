// Canal del simulador: lo que el sistema "envía" queda en sim_outbox y el panel lo muestra
// en el teléfono correspondiente. Misma interfaz que el canal de WhatsApp.
export const crearCanalSim = (db) => ({
  nombre: 'sim',
  enviar: (wa_id, salida) => db.insert('sim_outbox', { wa_id, payload: salida }),
  // En el simulador una plantilla se ve como un mensaje con sus botones
  enviarPlantilla: (wa_id, { nombre, variables = [], payloads = [], titulos = [] }) => db.insert('sim_outbox', { wa_id,
    payload: { plantilla: nombre, texto: `[plantilla ${nombre}] ` + variables.join(' · '), botones: payloads.map((id, i) => ({ id, titulo: titulos[i] ?? id })) } }),
});

// Con WhatsApp activado, el simulador sigue funcionando: los números que escribieron desde el
// simulador reciben en el simulador; todos los demás (clientes reales, repartidores, el dueño) por WhatsApp.
export function crearCanalMixto(db, wa) {
  const sim = crearCanalSim(db);
  const cual = async (wa_id) => {
    const [c] = await db.select('conversations', { where: { wa_id, line: 'principal' }, limit: 1, columns: 'state' });
    return c?.state?.canal === 'sim' ? sim : wa;
  };
  return {
    nombre: 'mixto', canalDe: cual, descargarMedia: wa.descargarMedia,
    async enviar(wa_id, salida) { return (await cual(wa_id)).enviar(wa_id, salida); },
    async enviarPlantilla(wa_id, p) { return (await cual(wa_id)).enviarPlantilla(wa_id, p); },
  };
}
