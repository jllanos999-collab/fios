// Plan del video de fundadores. Los cortes caen en el pulso de la música: 100 por minuto = 0.6 s = 18 cuadros.
// Tiempos en segundos de la escena o en la palabra del guion ('ola?' = al empezar; 'ola?>' = al terminar).
// holds: pausa extra en la voz, solo después de un punto
// fia: gesto · 'face:' cara · 'st:' postura de piernas · 'spin:' vueltas · 'jump:' altura · 'turn:' grados
// fx: efectos de sonido (musica.py)
export const FPS = 30, PULSO = 0.6;
const P = (n) => +(n * PULSO).toFixed(4);
export const PLAN = {
  '01-ola': { dur: P(5), lead: 0.45, fia: [[0, 'surprise', { hold: 2.6, face: 'surprise' }], ['ola?', 'face:concern', { off: 0.2, dur: 9 }]],
    fx: [[0, 'mar', { g: 0.45 }], [0.02, 'golpe', { g: 0.5 }], [0.1, 'monedas'], ['se', 'pop', { g: 0.6 }], ['como', 'pop', { g: 0.6 }], ['ola?', 'golpe', { g: 0.3 }], [2.08, 'ola']] },
  '02-hola': { dur: P(6), lead: 0.02, fia: [[0, 'st:base'], [0.12, 'spin:1'], [0.2, 'face:happy', { dur: 3 }], [1.5, 'wave', { hold: 1.6 }]],
    fx: [[0, 'impacto'], [0.5, 'ola', { g: 0.7 }], ['Soy', 'brillo'], ['Fia,', 'golpe', { g: 0.6 }], ['Fi.OS.', 'campana']] },
  // la parte sincera: música tranquila. La pausa (holds) va después del punto
  '02b-quien': { dur: P(14), lead: 0.35, holds: { 'aquí.': 0.35 }, fia: [[0, 'st:relax'], [0.12, 'explain', { hold: 2.5, face: 'sonrisa' }], ['Es', 'think', { hold: 2.0, off: 0.15, face: 'concern' }], ['queremos', 'cheer', { hold: 1.7, off: 0.1, face: 'happy' }]],
    fx: [[0.05, 'brillo', { g: 0.6 }], ['creó', 'teclas', { d: 1.7, g: 0.8 }], ['aquí.>', 'campana', { g: 0.5, off: 0.06 }], ['aquí.>', 'aire', { off: 0.15, g: 0.6 }], ['fácil', 'golpe', { g: 0.35, off: -0.1 }], ['endeudarse', 'golpe', { g: 0.3, off: 0.1 }], ['si', 'golpe', { g: 0.3, off: -0.1 }], ['te', 'golpe', { g: 0.3, off: -0.05 }], ['cambiar', 'aire', { off: -0.15, g: 0.7 }], ['cambiar', 'brillo', { off: 0.05, g: 0.6 }], ['eso.>', 'campana', { off: 0.0, g: 0.8 }]] },
  '03-busco': { dur: P(10), lead: 0.3, fia: [[0, 'st:relax'], [0.05, 'present', { hold: 0.9, face: 'sonrisa' }], ['en', 'cheer', { hold: 1.6, off: -0.15 }], [2.95, 'st:base'], ['gente', 'explain', { hold: 2.2, face: 'sonrisa' }], ['antes', 'peace', { hold: 1.9 }]],
    fx: [['Busco', 'pop'], ['fundadores', 'golpe'], ['en', 'aire', { off: -0.25, g: 0.7 }], ['República', 'mapa'], [3.0, 'aire'], [3.05, 'pop'], [3.2, 'pop'], [3.35, 'pop'], ['antes', 'golpe', { g: 0.6 }], [5.4, 'pop']] },
  '04-solicitud': { dur: P(6), lead: 0.35, fia: [[0, 'st:relax'], [0.0, 'turn:14'], [0.1, 'present', { hold: 2.3, face: 'sonrisa' }], [2.95, 'face:happy', { dur: 1 }]],
    fx: [[0, 'aire', { off: -0.15 }], [0.05, 'numero'], [0.5, 'teclas', { d: 1.35 }], [1.95, 'lapiz', { d: 1.0 }], [3.1, 'listo']] },
  '05-id': { dur: P(8), lead: 0.3, fia: [[0, 'think', { hold: 1.0 }], ['mensaje', 'surprise', { hold: 0.7, off: -0.1, face: 'happy' }], ['ID', 'present', { hold: 1.9, face: 'sonrisa' }]],
    fx: [[0, 'aire', { off: -0.15 }], [0.05, 'numero'], ['llega', 'mensaje'], ['ID', 'golpe', { g: 0.6, off: -0.1 }], ['enlace', 'mensaje', { g: 0.7 }]] },
  '06-misiones': { dur: P(11), lead: 0.3, fia: [[0, 'st:relaxR'], [0.05, 'present', { hold: 1.9, face: 'sonrisa' }], ['pruebas,', 'explain', { hold: 1.2, face: 'sonrisa' }], ['falla', 'think', { hold: 0.7, off: -0.2 }], ['mejoramos', 'cheer', { hold: 1.7, off: -0.1 }]],
    fx: [[0, 'aire', { off: -0.15 }], [0.05, 'numero'], [0.55, 'visto', { n: 0 }], [0.8, 'visto', { n: 1 }], [1.05, 'visto', { n: 2 }], [1.3, 'visto', { n: 3 }], [1.55, 'visto', { n: 4 }], [1.8, 'visto', { n: 5 }], ['pruebas,', 'pop'], ['falla', 'pop'], ['falla', 'teclas', { d: 0.7, off: -0.1 }], ['mejoramos', 'listo', { g: 0.6 }], ['juntos.>', 'brillo']] },
  '07-premio': { dur: P(13), lead: 0.6, fia: [[0, 'st:base'], [0, 'turn:0'], [0.2, 'think', { hold: 1.7 }], [3.0, 'jump:0.24'], [3.0, 'cheer', { hold: 1.9 }], ['tarjeta', 'explain', { hold: 1.4, face: 'sonrisa', off: -0.1 }], ['Fundador.', 'cheer', { hold: 1.7, face: 'happy' }]],
    fx: [[0, 'aire', { off: -0.15 }], ['qué', 'pop'], [1.85, 'redoble', { d: 1.15 }], [3.0, 'impacto'], [3.02, 'confeti'], ['Plan', 'golpe', { g: 0.6 }], ['tarjeta', 'aire', { off: -0.35 }], ['tarjeta', 'brillo', { off: 0.35 }], ['Miembro', 'golpe', { g: 0.7 }]] },
  '07b-meta': { dur: P(12), lead: 0.45, holds: { 'financie.': 0.1 }, fia: [[0, 'st:relax'], [0, 'turn:12'], ['soy', 'palabra', { hold: 1.7, off: -0.3, face: 'sonrisa' }], ['app', 'heart', { hold: 1.7, off: 0, face: 'sonrisa' }], ['financie.>', 'turn:0', { off: -0.2 }], ['Ahí', 'menique', { hold: 1.9, off: -0.35, face: 'happy' }]],
    fx: [[0, 'aire', { off: -0.15 }], [0.25, 'pop', { g: 0.7 }], ['sincera:', 'brillo', { g: 0.5 }], ['lanzamos', 'pop', { g: 0.5 }], ['validada', 'visto', { n: 1 }], ['fintech', 'visto', { n: 3 }], ['Ahí', 'aire', { off: -0.3, g: 0.7 }], ['cumplo.', 'golpe', { g: 0.4, off: -0.08 }], ['cumplo.>', 'listo', { off: -0.02, g: 0.7 }]] },
  '08-ojo': { dur: P(17), lead: 0.3, fia: [[0, 'st:base'], [0, 'face:neutral'], ['no', 'point', { hold: 1.6, off: -0.15, face: 'neutral' }], ['pagas', 'explain', { hold: 2.3, off: -0.15, face: 'sonrisa' }], ['chele,', 'face:wink', { dur: 0.8 }], ['claves', 'st:relax', { off: -0.3 }], ['banco.>', 'heart', { hold: 3.4, off: 0.15, face: 'sonrisa' }], [8.6, 'face:happy', { dur: 2 }]],
    fx: [[0.02, 'alerta'], ['no', 'aire', { off: -0.15 }], ['inversión.', 'sello'], ['chele,', 'sello', { g: 0.8 }], ['claves', 'candado', { off: 0.1 }], ['Recuerda', 'brillo', { off: -0.1 }], ['práctica:', 'golpe', { g: 0.6 }], ['dinero', 'pop'], ['real.>', 'campana', { off: -0.04 }]] },
  '09-final': { dur: P(20), lead: 0.3, fia: [[0, 'st:relax'], [0.05, 'explain', { hold: 1.1, face: 'neutral' }], ['busco#2', 'think', { hold: 0.7, off: -0.1 }], ['cumpla.', 'peace', { hold: 0.6, off: -0.1 }], ['¿Eres', 'teBusco', { hold: 1.5, off: -0.35, face: 'neutral' }], ['Escríbeme', 'explain', { hold: 1.9, off: -0.1, face: 'sonrisa' }], [7.5, 'st:base'], [7.6, 'wave', { hold: 2.1, face: 'sonrisa' }], [10.35, 'peace', { hold: 2, face: 'wink' }]],
    fx: [[0, 'aire', { off: -0.15 }], ['mucha', 'multitud'], ['cumpla.', 'visto', { n: 5 }], ['tú?', 'impacto', { g: 0.8 }], ['Escríbeme', 'mensaje'], ['fundador.', 'teclas', { d: 0.75 }], ['fundador.>', 'enviar', { off: 0.12 }], [8.4, 'impacto', { g: 0.7 }], [8.5, 'campana'], [8.8, 'mar', { g: 0.6 }]] },
};
for (const p of Object.values(PLAN)) p.app = false; // las pantallas las pone escena.js
// escenas que muestran la frase entera en letras grandes: sin subtítulos
export const SIN_SUBS = ['01-ola', '02-hola', '02b-quien', '03-busco', '07-premio', '07b-meta', '09-final'];
