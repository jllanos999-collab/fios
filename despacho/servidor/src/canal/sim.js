// Canal del simulador: lo que el sistema "envía" queda en sim_outbox y el panel lo muestra
// en el teléfono correspondiente. Misma interfaz que el canal de WhatsApp.
export const crearCanalSim = (db) => ({
  nombre: 'sim',
  enviar: (wa_id, salida) => db.insert('sim_outbox', { wa_id, payload: salida }),
});
