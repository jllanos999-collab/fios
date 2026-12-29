// Montos en español dominicano → { value (unidades mayores), minor, currency, ambiguous[] }.
// Determinístico: NO usa IA. Sirve para verificar lo que la IA dice haber oído o leído.

const UNIDADES = {
  cero: 0, un: 1, uno: 1, una: 1, dos: 2, tres: 3, cuatro: 4, cinco: 5, seis: 6, siete: 7, ocho: 8, nueve: 9,
  diez: 10, once: 11, doce: 12, trece: 13, catorce: 14, quince: 15, dieciseis: 16, diecisiete: 17,
  dieciocho: 18, diecinueve: 19, veinte: 20, veintiun: 21, veintiuno: 21, veintiuna: 21, veintidos: 22,
  veintitres: 23, veinticuatro: 24, veinticinco: 25, veintiseis: 26, veintisiete: 27, veintiocho: 28,
  veintinueve: 29, treinta: 30, cuarenta: 40, cincuenta: 50, sesenta: 60, setenta: 70, ochenta: 80, noventa: 90,
  cien: 100, ciento: 100, doscientos: 200, doscientas: 200, trescientos: 300, trescientas: 300,
  cuatrocientos: 400, cuatrocientas: 400, quinientos: 500, quinientas: 500, seiscientos: 600, seiscientas: 600,
  setecientos: 700, setecientas: 700, ochocientos: 800, ochocientas: 800, novecientos: 900, novecientas: 900,
};

// Palabras que la voz a texto confunde con facilidad (decenas contra "-ce"/"dieci-", dos/doce…)
const CONFUSABLES = new Set(['dos', 'doce', 'trece', 'treinta', 'catorce', 'cuarenta', 'quince', 'cincuenta',
  'dieciseis', 'sesenta', 'diecisiete', 'setenta', 'dieciocho', 'ochenta', 'diecinueve', 'noventa',
  'cien', 'ciento', 'seiscientos', 'setecientos']);

const MONEDAS = [
  { re: /\b(us\s?\$|usd|d[oó]lar(es)?|dolares|verdes?)\b|us\$/i, currency: 'USD' },
  { re: /\b(rd\s?\$|dop|pesos?|cheles?)\b|rd\$/i, currency: 'DOP' },
];

export const normalizar = (t) => String(t ?? '')
  .toLowerCase()
  .normalize('NFD').replace(/[\u0300-\u036f]/g, '')
  .replace(/\s+/g, ' ')
  .trim();

function monedaDe(texto) {
  const hits = MONEDAS.filter((m) => m.re.test(texto)).map((m) => m.currency);
  if (hits.length === 1) return hits[0];
  if (hits.length > 1) return 'mixed';
  return 'unspecified';   // "$500" en RD es ambiguo: no se asume
}

// Forma dominicana de decir dinero: "tres y medio" = 350, "uno y medio" = 150, "dos mil y medio" = 2,500.
// Con dólares sí es literal ("tres y medio dólares" = 3.50). Si le sigue una medida ("dos y media libras") no es dinero.
const MEDIDA = '(?:libras?|lbs?|kilos?|galon(?:es)?|litros?|docenas?|onzas?|metros?|pies|yardas?|cajas?|fundas?|horas?|kilometros?|km|cuadras?)';
export const HAY_MEDIDA = new RegExp(`(?<![a-z])${MEDIDA}(?![a-z])`);
const SIN_ESE = { do: 2, tre: 3, sinco: 5, sei: 6, nuebe: 9 };   // como lo escribe mucha gente
const Y_MEDIO = new RegExp(`(?<![a-z0-9.,])(mil|(?:uno|una|un|dos|do|tres|tre|cuatro|cinco|sinco|seis|sei|siete|ocho|nueve|nuebe|[1-9])(?= ?(?:mil |y |½)))( mil)?(?: y (?:medi[oa]|1/2)|\\s?½)(?![a-z])(?! ${MEDIDA}(?![a-z]))`);
export function montoYMedio(texto) {
  const m = String(texto ?? '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/\s+/g, ' ').match(Y_MEDIO);
  if (!m) return null;
  if (m[1] === 'mil') return { cita: m[0], n: 1, mil: true, value: 1500 };
  const n = UNIDADES[m[1]] ?? SIN_ESE[m[1]] ?? Number(m[1]);
  return { cita: m[0], n, mil: !!m[2], value: m[2] ? n * 1000 + 500 : n * 100 + 50 };
}

// Precios de lo que piden: "un pica pollo DE dos y medio y un jugo DE uno y medio" → las citas de cada uno.
// "devuelta de dos y medio" no es precio: es con cuánto paga.
export function preciosYMedio(texto) {
  const t = normalizar(texto);
  return [...t.matchAll(new RegExp(Y_MEDIO.source, 'g'))]
    .filter((m) => /(?<![a-z])de $/.test(t.slice(0, m.index)) && !/(devuelta|vuelta|vuelto|menudo|cambio|billete|papeleta) de $/.test(t.slice(0, m.index)))
    .map((m) => m[0]);
}

// "mil quinientos" → 1500 ; "ochocientos noventa y dos" → 892 ; null si no son números
export function palabrasANumero(frase) {
  const tokens = normalizar(frase).replace(/[^a-z\s]/g, ' ').split(' ').filter((w) => w && w !== 'y');
  if (!tokens.length) return null;
  let total = 0, actual = 0, vistos = 0, previa = '';
  for (const w of tokens) {
    // "dos cincuenta" = 250, "tres veinticinco" = 325 (nadie dice así 52 ni 28)
    if (w in UNIDADES && w !== previa && UNIDADES[w] >= 10 && UNIDADES[w] < 100 && actual >= 1 && actual <= 9 && previa !== 'un' && previa !== 'una') { actual = actual * 100 + UNIDADES[w]; vistos++; }
    else if (w in UNIDADES) { actual += UNIDADES[w]; vistos++; }
    else if (w === 'mil') { total += (actual || 1) * 1000; actual = 0; vistos++; }
    else if (w === 'millon' || w === 'millones') { total += (actual || 1) * 1_000_000; actual = 0; vistos++; }
    else return null;
    previa = w;
  }
  return vistos ? total + actual : null;
}

// Encuentra el primer monto en un texto libre.
export function parsearMonto(texto) {
  const crudo = String(texto ?? '');
  const t = normalizar(crudo);
  const ambiguous = [];
  const currency = monedaDe(t);
  if (currency === 'unspecified') ambiguous.push('moneda_no_dicha');
  if (currency === 'mixed') ambiguous.push('dos_monedas_en_la_frase');

  // 0) "tres y medio" = 350 (va primero: en "2 pizzas de tres y medio" el monto no es el 2)
  const ym = montoYMedio(crudo);
  if (ym) {
    const value = currency === 'USD' && !ym.mil ? ym.n + 0.5 : ym.value;
    return { value, minor: Math.round(value * 100), currency, ambiguous, source: 'y_medio' };
  }
  if (/\by medi[oa]\b|½/.test(t) || /½/.test(crudo)) return null;   // "veinte y medio": no se adivina, se pregunta

  // 1) Dígitos: 1,500 · 1,500.50 · 892.50 · 1500 · 1.500 (ambiguo)
  const d = t.match(/(\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?)/);
  if (d) {
    let s = d[1], value;
    if (/^\d{1,3}\.\d{3}$/.test(s)) {           // "1.500": ¿mil quinientos o uno con cinco?
      ambiguous.push('formato_punto_miles');
      value = Number(s.replace('.', ''));
    } else if (/^\d{1,3}(,\d{3})+(\.\d{1,2})?$/.test(s)) {
      value = Number(s.replace(/,/g, ''));       // estilo RD/EE.UU.: coma miles, punto decimal
    } else if (/^\d{1,3}(\.\d{3})+(,\d{1,2})?$/.test(s)) {
      value = Number(s.replace(/\./g, '').replace(',', '.'));
    } else {
      value = Number(s.replace(',', '.'));
    }
    return { value, minor: Math.round(value * 100), currency, ambiguous, source: 'digits' };
  }

  // 2) Palabras: busca el PRIMER tramo numérico dentro de la frase
  //    "cobré ochocientos noventa y dos con cincuenta pesos" → 892.50
  const tokens = t.replace(/[^a-z\s]/g, ' ').split(/\s+/).filter(Boolean);
  const esNum = (w) => w in UNIDADES || ['mil', 'millon', 'millones'].includes(w);
  // "un/una/uno" sueltos son artículos ("cobré una parte"), no montos
  const ini = tokens.findIndex((w, i) => esNum(w) && !(['un', 'una', 'uno'].includes(w) && !esNum(tokens[i + 1] ?? '')));
  if (ini < 0) return null;
  let finTramo = ini;
  while (finTramo + 1 < tokens.length && (esNum(tokens[finTramo + 1]) ||
         (['y', 'con'].includes(tokens[finTramo + 1]) && esNum(tokens[finTramo + 2] ?? '')))) finTramo++;
  const tramo = tokens.slice(ini, finTramo + 1).join(' ');
  const [entera, dec] = tramo.split(/\bcon\b/);
  const vEntera = palabrasANumero(entera);
  if (vEntera == null) return null;
  const vDec = dec ? palabrasANumero(dec) : 0;
  if (dec && vDec == null) return null;
  const words = tramo.split(/\s+/);
  if (words.some((w) => CONFUSABLES.has(w))) ambiguous.push('palabra_confundible');
  // "dos cincuenta dólares" = US$2.50, no 250
  const corto = currency === 'USD' && /^(uno|dos|tres|cuatro|cinco|seis|siete|ocho|nueve) [a-z]+$/.test(entera.trim()) && vEntera >= 110 && vEntera < 1000;
  const value = (corto ? vEntera / 100 : vEntera) + (vDec || 0) / 100;
  return { value, minor: Math.round(value * 100), currency, ambiguous, source: 'words' };
}

// Los números que se dicen en un texto, cada uno COMPLETO: "pago con un papel de mil quinientos" → ['mil quinientos'].
// "una pizza" o "media libra" no son números de dinero.
const COMO_SE_DICE = { do: 'dos', tre: 'tres', sinco: 'cinco', sei: 'seis', nuebe: 'nueve', media: 'medio' };
export function numerosDichos(texto) {
  const w = normalizar(texto).replace(/(\d)[.,](?=\d)/g, '$1').replace(/(\d)(?=[a-z$])|([a-z$])(?=\d)/g, '$1$2 ').replace(/[^a-z0-9 ]/g, ' ').split(' ').filter(Boolean)
    .map((x, i, l) => (x in COMO_SE_DICE && (x === 'media' || l[i + 1] === 'y' || l[i + 1] === 'mil') ? COMO_SE_DICE[x] : x));
  const esNum = (x) => x != null && (/^\d+$/.test(x) || x in UNIDADES || ['mil', 'millon', 'millones', 'medio'].includes(x));
  const salida = [];
  for (let i = 0; i < w.length; i++) {
    if (!esNum(w[i])) continue;
    let j = i;
    // "mil y medio", "treinta y cinco" son un solo número; "500 y 2 refrescos" son dos cosas
    while (w[j] !== 'medio' && (esNum(w[j + 1]) || (['y', 'con'].includes(w[j + 1]) && (w[j + 2] === 'medio' || (esNum(w[j + 2]) && !/\d/.test(w[j] + w[j + 2])))))) j++;
    const tramo = w.slice(i, j + 1).filter((x, k, l) => !(k === 0 && l.length > 1 && x === 'un'));
    if (tramo.length > 1 || !['un', 'una', 'uno', 'medio'].includes(tramo[0])) salida.push(tramo.join(' '));
    i = j;
  }
  return salida;
}
// ¿La cita dice el mismo monto que el texto, aunque se salte palabras? "pago con mil" sale de "pago con un papel de mil", pero no de "mil quinientos"
export function mismoMonto(cita, texto) {
  const a = numerosDichos(cita), b = numerosDichos(texto);
  return a.length > 0 && a.every((x) => b.includes(x)) && (monedaDe(normalizar(cita)) !== 'USD' || ['USD', 'mixed'].includes(monedaDe(normalizar(texto))));
}

// Convierte un monto a la moneda del pedido con la tasa congelada.
export function equivalente(minor, from, to, usdToDop) {
  if (from === to) return minor;
  if (!(usdToDop > 0)) throw new Error('FX_RATE_MISSING');
  return from === 'USD' ? Math.round(minor * usdToDop) : Math.round(minor / usdToDop);
}

export const formatear = (minor, currency) =>
  (currency === 'USD' ? 'US$' : 'RD$') +
  (minor / 100).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
