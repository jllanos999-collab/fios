import test from 'node:test';
import assert from 'node:assert/strict';
import { montoYMedio, preciosYMedio, parsearMonto, palabrasANumero, equivalente } from '../lib/numeros.js';

test('palabras a número', () => {
  assert.equal(palabrasANumero('mil quinientos'), 1500);
  assert.equal(palabrasANumero('ochocientos noventa y dos'), 892);
  assert.equal(palabrasANumero('dos mil trescientos cuarenta y cinco'), 2345);
  assert.equal(palabrasANumero('veintiún'), 21);
  assert.equal(palabrasANumero('casa verde'), null);
});

test('montos dominicanos con moneda', () => {
  assert.deepEqual(pick(parsearMonto('cobré 15 dólares')), [1500, 'USD']);
  assert.deepEqual(pick(parsearMonto('RD$1,150.50')), [115050, 'DOP']);
  assert.deepEqual(pick(parsearMonto('US$20')), [2000, 'USD']);
  assert.deepEqual(pick(parsearMonto('ochocientos noventa y dos con cincuenta pesos')), [89250, 'DOP']);
  assert.deepEqual(pick(parsearMonto('di 42 con 50 de vuelto en pesos')), [4200, 'DOP']); // dígitos: toma el primero
});

test('ambigüedades que obligan a preguntar', () => {
  assert.ok(parsearMonto('cobré 500').ambiguous.includes('moneda_no_dicha'));
  assert.ok(parsearMonto('$500').ambiguous.includes('moneda_no_dicha'));           // "$" solo no dice la moneda
  assert.ok(parsearMonto('1.500 pesos').ambiguous.includes('formato_punto_miles'));
  assert.ok(parsearMonto('quince dólares').ambiguous.includes('palabra_confundible')); // ¿quince o cincuenta?
  assert.ok(parsearMonto('20 dólares y 100 pesos').ambiguous.includes('dos_monedas_en_la_frase'));
});

test('conversión con tasa congelada', () => {
  assert.equal(equivalente(1500, 'USD', 'DOP', 59.5), 89250);
  assert.equal(equivalente(89250, 'DOP', 'USD', 59.5), 1500);
  assert.equal(equivalente(500, 'DOP', 'DOP', 59.5), 500);
  assert.throws(() => equivalente(1, 'USD', 'DOP', undefined), /FX_RATE_MISSING/);
});

const pick = (m) => [m.minor, m.currency];

test('monto en palabras dentro de una frase', () => {
  assert.deepEqual(pick(parsearMonto('ya cobré cincuenta dólares del pedido')), [5000, 'USD']);
  assert.deepEqual(pick(parsearMonto('me salió en mil doscientos cincuenta pesos')), [125000, 'DOP']);
  assert.equal(parsearMonto('llegué donde el cliente'), null);
});

test('artículos no son montos', () => {
  assert.equal(parsearMonto('cobré una parte nada más'), null);
  assert.deepEqual(pick(parsearMonto('un mil quinientos pesos')), [150000, 'DOP']);
});

test('dominicano: "tres y medio" son 350 pesos', () => {
  const v = (t) => parsearMonto(t)?.value;
  for (const [t, x] of [['uno y medio', 150], ['dos y medio', 250], ['Tres y medio, es decir 350', 350], ['tres y media', 350], ['nueve y medio', 950],
    ['3 y medio', 350], ['3½', 350], ['mil y medio', 1500], ['tre y medio', 350], ['do y medio', 250], ['dos mil y medio de compra', 2500], ['dos mil y medio', 2500], ['2 pizzas de tres y medio', 350],
    ['dos cincuenta', 250], ['uno cincuenta', 150], ['tres veinticinco', 325], ['mil dos cincuenta', 1250]]) assert.equal(v(t), x, t);
  assert.deepEqual(pick(parsearMonto('tres y medio dólares')), [350, 'USD']);
  assert.deepEqual(pick(parsearMonto('dos cincuenta dólares')), [250, 'USD']);
  assert.ok(!parsearMonto('pago con dos y medio').ambiguous.includes('palabra_confundible'));
  // Lo de siempre no cambia
  for (const [t, x] of [['cincuenta y dos', 52], ['ochocientos noventa y dos', 892], ['veinte cinco', 25], ['mil quinientos', 1500], ['ciento cincuenta', 150], ['dos mil trescientos', 2300]]) assert.equal(v(t), x, t);
  assert.equal(parsearMonto('veinte y medio'), null);
  assert.equal(montoYMedio('dos y media libras de pollo'), null);
});

test('precios dichos dentro del pedido', () => {
  assert.deepEqual(preciosYMedio('un pica pollo de dos y medio y un jugo de uno y medio'), ['dos y medio', 'uno y medio']);
  assert.deepEqual(preciosYMedio('mándeme devuelta de tres y medio'), []);
  assert.deepEqual(preciosYMedio('pago con tres y medio'), []);
  assert.deepEqual(preciosYMedio('un pollo de dos y media libras'), []);
});
