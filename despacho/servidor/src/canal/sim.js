// Canal del simulador: lo que el sistema "envía" queda en sim_outbox y el panel lo muestra
// en el teléfono correspondiente. Misma interfaz que el canal de WhatsApp.
export const crearCanalSim = (db) => ({
  nombre: 'sim',
  enviar: (wa_id, salida) => db.insert('sim_outbox', { wa_id, payload: salida }),
});

// Con WhatsApp activado, el simulador sigue funcionando: los números que escribieron desde el
// simulador reciben en el simulador; todos los demás (clientes reales, repartidores, el dueño) por WhatsApp.
export function crearCanalMixto(db, wa) {
  const sim = crearCanalSim(db);
  return {
    nombre: 'mixto', descargarMedia: wa.descargarMedia,
    async enviar(wa_id, salida) {
      const [c] = await db.select('conversations', { where: { wa_id, line: 'principal' }, limit: 1, columns: 'state' });
      return (c?.state?.canal === 'sim' ? sim : wa).enviar(wa_id, salida);
    },
  };
}
