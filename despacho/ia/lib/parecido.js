// Compara lo que escribió la gente con lo que entendió la IA sin ponerse pesado con la ortografía:
// "kiero una bara de salami" y "quiero una barra de salami" son lo mismo. Sirve para productos y negocios;
// los montos se leen aparte y tal cual (numeros.js).
import { normalizar } from './numeros.js';

export const limpio = (t) => normalizar(t).replace(/[^a-z0-9$ ]/g, ' ').replace(/\s+/g, ' ').trim();

// Cómo suena una palabra: h muda, b/v, c/s/z, ll/y, k/qu, letras dobles y eses finales que no se pronuncian
export const suena = (w) => (/\d/.test(w) ? w : w.replace(/ch/g, 'X').replace(/h/g, '').replace(/ll/g, 'y').replace(/qu(?=[ei])/g, 'k')
  .replace(/gu(?=[ei])/g, 'G').replace(/g(?=[ei])/g, 'j').replace(/c(?=[ei])/g, 's').replace(/[cq]/g, 'k').replace(/[zx]/g, 's')
  .replace(/v/g, 'b').replace(/G/g, 'g').replace(/(.)\1+/g, '$1').replace(/(?<=.)s$/, ''));

// Letras de diferencia entre dos palabras (dos letras cambiadas de lugar cuentan como una)
export function distancia(a, b) {
  let antes = [], fila = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    const nueva = [i];
    for (let j = 1; j <= b.length; j++) {
      nueva[j] = Math.min(fila[j] + 1, nueva[j - 1] + 1, fila[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) nueva[j] = Math.min(nueva[j], antes[j - 2] + 1);
    }
    antes = fila; fila = nueva;
  }
  return fila[b.length];
}

// Suenan igual, o son largas y difieren en una letra ("salmi" y "salami" no; "jabón" y "jamón" tampoco: son cortas)
export function parecida(a, b) {
  const x = suena(a), y = suena(b);
  if (x === y) return true;
  return Math.min(x.length, y.length) >= 6 && !/\d/.test(x + y) && distancia(x, y) <= (Math.max(x.length, y.length) >= 10 ? 2 : 1);
}

// Palabras que dicen algo (sin artículos ni "quiero", "mándame", "por favor"…)
const RELLENO = new Set(('una uno unos unas que quiero kiero quisiera dame deme mandame mandeme traeme traigame comprame compreme buscame ' +
  'busqueme necesito para por con sin del los las favor esa ese eso esta este esto ahi aqui tambien entonces pero mas algo usted ' +
  'tienen tiene hay puede puedes pueden donde les nos').split(' '));
export const claves = (t) => limpio(t).split(' ').filter((w) => (w.length > 2 || /\d/.test(w)) && !RELLENO.has(w));

// ¿Todas las palabras que dicen algo en la cita están en lo que escribió la persona? ("cocacola" = "coca cola")
export function dichoAsi(cita, fuente) {
  const q = claves(cita);
  if (!q.length) return false;
  const palabras = limpio(fuente).split(' '), corrido = suena(palabras.join('').replace(/\d/g, ''));
  return q.every((w) => palabras.some((x) => parecida(w, x)) || (w.length > 3 && !/\d/.test(w) && corrido.includes(suena(w))));
}

// ---------------------------------------------------------------- nombres de negocios
const TIPOS = { super: 'super', supermercado: 'super', supermercados: 'super', hipermercado: 'super', colmado: 'colmado', colmadon: 'colmado',
  farmacia: 'farmacia', botica: 'farmacia', restaurante: 'restaurante', restaurant: 'restaurante', comedor: 'restaurante', cafeteria: 'cafeteria',
  pizzeria: 'pizzeria', panaderia: 'panaderia', reposteria: 'reposteria', ferreteria: 'ferreteria', tienda: 'tienda' };
const SUELTAS = new Set('la el los las lo de del y e en un una al a don dona negocio local sucursal higuey'.split(' '));
function partes(nombre) {
  const todas = limpio(nombre).split(' ').filter((w) => w && !SUELTAS.has(w));
  return { todas, nucleo: todas.filter((w) => !TIPOS[w]), tipos: todas.map((w) => TIPOS[w]).filter(Boolean) };
}
const esta = (w, lista) => lista.some((x) => parecida(w, x));

// ¿"don beto" es "Pollos Don Beto"? Sí. ¿"Plaza Central" es "Farmacia Central"? No. ¿"Colmado La Esquina" es "Súper La Esquina"? Tampoco.
export function mismoNegocio(dicho, registrado) {
  const d = partes(dicho), r = partes(registrado);
  if (!d.nucleo.length || !r.todas.length) return false;
  if (d.tipos.length && r.tipos.length && !d.tipos.some((x) => r.tipos.includes(x))) return false;
  return d.nucleo.every((w) => esta(w, r.todas)) || (r.todas.length > 1 && r.todas.every((w) => esta(w, d.todas)));
}

// ¿Es el mismo lugar de compra, dicho con más o menos detalle? "el colmado" → "el colmado de Juan", "La Sirena" → "La Sirena y Yulissa"
export const mismoLugar = (a, b) => !partes(a).nucleo.length || !partes(b).nucleo.length || mismoNegocio(a, b) || mismoNegocio(b, a);

// ¿Alguien nombró ese negocio en la conversación? Con manga ancha, porque se escribe como suena: "litel sisar" es Little Caesars
export function loNombraron(nombre, textos) {
  if (textos.some((t) => dichoAsi(nombre, t))) return true;
  const { nucleo } = partes(nombre);
  return textos.some((t) => {
    const palabras = limpio(t).split(' ').map(suena);
    return nucleo.map(suena).some((w) => w.length > 3 && palabras.some((x) => x.length > 3 && distancia(w, x) / Math.max(w.length, x.length) <= 0.34));
  });
}
