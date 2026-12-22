// Plan del video de actualización (mismo formato que ../tutorial/plan.mjs): cámara, pausas y gestos de Fia por palabra.
// Las pausas (holds) van solo después de un punto: en medio de una frase se oyen como un corte.
export const FPS = 30;
export const PLAN = {
  '00-hola': { mode: 'host', lead: 0.8, tail: 0.7, fia: [['Hola', 'wave'], ['nuevas,', 'cheer'], ['enseño', 'explain']] },
  '01-version': { lead: 1.0, tail: 1.5, holds: { 'vieja.': 0.5 },
    fia: [['versión.', 'explain'], ['Configuración', 'pointSide', { off: -0.3 }], ['simulación,', 'think'], ['reciente.', 'face:happy']] },
  '02-aviso': { lead: 0.7, tail: 1.3, fia: [['desinstalarla', 'explain'], ['borra', 'face:concern', { dur: 2.2 }]] },
  '03-id': { lead: 0.6, tail: 1.5, holds: { 'Misiones.': 1.0 }, fia: [['guarda', 'explain'], ['Misiones.', 'pointSide', { off: -0.3 }], ['compartas.', 'think']] },
  '04-exportar': { lead: 0.6, tail: 1.6, fia: [['registro', 'think'], ['Exportar', 'pointSide', { off: -0.3 }], ['Es', 'explain']] },
  '05-instalar': { lead: 0.6, tail: 1.2, fia: [['desinstala', 'explain'], ['mensaje', 'present'], ['Descargar', 'pointSide', { off: -0.3 }], ['pregunta,', 'think'], ['permite', 'explain']] },
  '06-entrar': { lead: 0.6, tail: 1.6, holds: { 'fundador.': 0.8, 'Continuar.': 1.6 }, fia: [['ID', 'explain'], ['Continuar.', 'pointSide', { off: -0.3 }], ['Cuenta', 'face:happy']] },
  '07-reciente': { lead: 0.8, tail: 1.9, holds: { 'nada.': 0.8 }, fia: [['reciente?', 'think'], ['borres', 'explain'], ['Descargar', 'pointSide', { off: -0.3 }], ['datos', 'heart']] },
  '08-iphone': { lead: 0.6, tail: 1.6, fia: [['iPhone?', 'peace'], ['cierra', 'explain'], ['ícono.', 'face:happy']] },
  '09-presupuesto': { lead: 0.6, tail: 1.6, fia: [['nuevo.', 'cheer'], ['cuatro:', 'explain'], ['gustos.', 'face:wink', { dur: 1.2 }], ['cambiar', 'pointSide', { off: -0.3 }]] },
  '10-ingresos': { lead: 0.6, tail: 1.6, fia: [['salario', 'explain'], ['quincena,', 'present']] },
  '11-deuda': { lead: 1.4, tail: 1.8, fia: [['deudas', 'think'], ['límite', 'face:happy']] },
  '12-voz': { lead: 0.6, tail: 1.8, holds: { 'voz.': 1.6, 'algo.': 0.8 }, fia: [['notas', 'pointSide', { off: -0.3 }], ['Reviso', 'explain'], ['preocupes:', 'heart'], ['permiso.', 'face:wink']] },
  '13-misiones': { lead: 0.6, tail: 1.6, fia: [['Misiones', 'face:happy'], ['botón.', 'cheer']] },
  '14-dolares': { lead: 0.6, tail: 2.2, holds: { 'dólares.': 0.8 }, fia: [['Inversiones,', 'pointSide', { off: -0.3 }], ['moneda', 'explain'], ['recibes', 'face:happy']] },
  '15-operar': { lead: 0.6, tail: 1.2, holds: { 'acciones.': 0.6 }, fia: [['Operar', 'pointSide', { off: -0.3 }], ['cripto,', 'explain'], ['práctica:', 'peace']] },
  '16-grafica': { lead: 0.6, tail: 3.4, fia: [['pantalla', 'present'], ['cuatro', 'surprise'], ['dibujos', 'explain']] },
  '17-orden': { lead: 0.6, tail: 1.8, holds: { 'dedo.': 2.0 }, fia: [['Stop', 'explain'], ['muévelos', 'pointSide', { off: -0.3 }], ['prepararte', 'heart'], ['autorizas.', 'face:wink']] },
  '18-alarma': { lead: 0.7, tail: 2.0, holds: { 'notificaciones.': 1.2 }, fia: [['alarma', 'explain'], ['Android', 'surprise'], ['cerrada.', 'face:happy']] },
  '19-aprender': { lead: 0.6, tail: 2.0, fia: [['Rendimiento', 'present'], ['Aprender', 'explain']] },
  '20-reportar': { lead: 0.6, tail: 1.6, holds: { 'envíalo.': 1.0 }, fia: [['falla', 'face:concern', { dur: 1.6 }], ['cuéntanos', 'explain'], ['muchísimo!', 'cheer']] },
  '21-cierre': { mode: 'host', lead: 0.8, tail: 3.0, fia: [['todo!', 'cheer'], ['Nos', 'wave'], ['app.>', 'peace', { off: 0.5 }]] },
};
