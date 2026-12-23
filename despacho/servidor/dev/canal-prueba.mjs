// Canal de pruebas (servidor local y pruebas automáticas): lo que el sistema "envía" queda en sim_outbox
// en vez de salir por WhatsApp. Misma interfaz que src/canal/whatsapp.js. No se publica en producción.
export const crearCanalSim = (db) => ({
  nombre: 'sim',
  enviar: (wa_id, salida) => db.insert('sim_outbox', { wa_id, payload: salida }),
  // Aquí una plantilla se ve como un mensaje con sus botones
  enviarPlantilla: (wa_id, { nombre, variables = [], payloads = [], titulos = [] }) => db.insert('sim_outbox', { wa_id,
    payload: { plantilla: nombre, texto: `[plantilla ${nombre}] ` + variables.join(' · '), botones: payloads.map((id, i) => ({ id, titulo: titulos[i] ?? id })) } }),
});
