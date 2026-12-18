import test from 'node:test';
import assert from 'node:assert/strict';
import { parsearMonto, palabrasANumero, equivalente } from '../lib/numeros.js';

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
