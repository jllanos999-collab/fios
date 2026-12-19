// Plan de cada escena: modo de cámara, márgenes, pausas extra y gestos de Fia ligados a palabras del guion.
// Palabras: 'toca#2' = la 2.ª vez que dice "toca"; 'paso>' = justo al terminar esa palabra.
// mode: 'host' = Fia sola de cuerpo entero; 'demo' = Fia a la izquierda y el teléfono a la derecha.
export const FPS = 30;

export const PLAN = {
  '00-hola': { mode: 'host', lead: 0.8, tail: 0.9,
    fia: [['Hola', 'wave'], ['enseño', 'explain'], ['paso#2', 'face:happy', { dur: 1.4 }]] },
  '01-solicitud': { lead: 1.0, tail: 1.6, holds: { 'datos>': 4.0, 'acuerdo.': 0.6, 'final,': 0.8, 'casillas,': 0.5, 'nombre': 0.6, 'dedo.': 0.9 },
    fia: [['solicitud.', 'explain'], ['Quiero', 'pointSide', { off: -0.3 }], ['datos', 'explain'], ['firma', 'heart'], ['último,', 'explain']] },
  '02-android': { lead: 0.6, tail: 1.4,
    fia: [['aprobemos,', 'cheer'], ['Android,', 'present'], ['pregunta,', 'think'], ['permite', 'explain']] },
  '03-iphone': { lead: 0.6, tail: 1.4,
    fia: [['iPhone?', 'peace'], ['Compartir,', 'explain'], ['Desde', 'face:happy', { dur: 1.2 }]] },
  '04-id': { lead: 0.6, tail: 1.4, holds: { 'fundador.': 0.8 },
    fia: [['ID', 'explain'], ['Continuar.', 'pointSide', { off: -0.3 }]] },
  '05-registro': { lead: 0.6, tail: 1.6, holds: { 'Personal.': 0.4, 'mes.': 0.9, 'tienes,': 0.4, 'emergencia.': 0.9, 'contraseña,': 1.6 },
    fia: [['Registrarme', 'pointSide', { off: -0.3 }], ['moneda', 'explain'], ['esencial,', 'explain'], ['nunca', 'think'], ['usuario', 'explain'], ['Crear', 'face:happy', { dur: 1.6 }]] },
  '06-cobro': { lead: 1.0, tail: 1.6,
    fia: [['cobraste', 'think'], ['sí,', 'present'], ['vez.', 'face:happy']] },
  '07-inicio': { lead: 0.6, tail: 1.4,
    fia: [['inicio.', 'present'], ['botones', 'explain'], ['Recuerda', 'peace']] },
  '08-tarjeta': { lead: 0.6, tail: 1.6, holds: { 'arriba.': 0.6 },
    fia: [['tarjeta?', 'surprise'], ['Desliza', 'pointSide', { off: -0.3 }], ['pagar,', 'explain'], ['cerrarla,', 'face:wink', { dur: 1.2 }]] },
  '09-gastos': { lead: 0.6, tail: 1.8, holds: { 'pago.': 3.2, 'fechas.': 0 },
    fia: [['gastos', 'explain'], ['nombre,', 'explain'], ['dos', 'think'], ['Quincenal', 'explain']] },
  '10-fia': { lead: 0.6, tail: 2.0, holds: { 'números.': 1.2 },
    fia: [['duda', 'think'], ['Fia.', 'heart'], ['Escríbeme', 'explain'], ['preocupes:', 'heart'], ['permiso.', 'face:wink']] },
  '11-misiones': { lead: 0.6, tail: 1.8, holds: { 'pasó': 0.8, 'envíalo.': 0.8 },
    fia: [['Misiones', 'present'], ['falla', 'face:concern', { dur: 1.6 }], ['cuéntanos', 'explain'], ['muchísimo!', 'cheer']] },
  '12-cierre': { mode: 'host', lead: 0.8, tail: 2.4,
    fia: [['todo!', 'cheer'], ['bienvenida', 'heart'], ['Nos', 'wave'], ['app.>', 'peace', { off: 0.3 }]] },
};
