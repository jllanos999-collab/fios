// Lo que escribió la gente contra lo que entendió la IA: la ortografía no importa, el dato sí.
import test from 'node:test';
import assert from 'node:assert/strict';
import { dichoAsi, loNombraron, mismoLugar, mismoNegocio } from '../lib/parecido.js';
import { mismoMonto, numerosDichos } from '../lib/numeros.js';

const tabla = (f, filas) => filas.forEach(([a, b, espera]) => assert.equal(f(a, b), espera, `${JSON.stringify(a)} | ${JSON.stringify(b)}`));

test('una cita con otra ortografía es la misma; otro producto u otra cantidad, no', () => tabla(dichoAsi, [
  ['quiero una barra de salami', 'kiero una bara de salami', true],
  ['una barra de salami en la sirena', 'En la sirena, quiero una barra de salami', true],
  ['una cocacola', 'una coca cola', true], ['una coca cola', 'mandame una cocacola fria', true],
  ['dos hamburguesas', 'do amburgesa con queso', true], ['cerveza presidente', 'una servesa precidente', true],
  ['pollo', 'un poyo frito', true], ['una habichuela', 'abichuelas guisadas', true], ['unos platanos', 'lo platano', true],
  ['una barra de salami induveca', 'quiero una barra de salami', false],   // la marca se la inventó
  ['un jamon', 'dame un jabon', false], ['un mofongo', 'quiero un sancocho', false],
  ['2 pizzas', 'quiero 20 pizzas', false], ['quiero una', 'Hola, buenas', false],
]));

test('el nombre de un negocio registrado se reconoce aunque lo digan a medias; uno parecido no es el mismo', () => tabla(mismoNegocio, [
  ['don beto', 'Pollos Don Beto', true], ['don veto', 'Pollos Don Beto', true], ['Pollos Don Beto Higüey', 'Pollos Don Beto', true],
  ['super la eskina', 'Súper La Esquina', true], ['supermercado la esquina', 'Súper La Esquina', true],
  ['la arepera', 'Arepera Venezolana (ejemplo)', true], ['la central', 'Farmacia Central', true], ['Farmacia Central de la Duarte', 'Farmacia Central', true],
  ['La Sirena', 'Súper La Esquina', false], ['Colmado La Esquina', 'Súper La Esquina', false], ['Plaza Central', 'Farmacia Central', false],
  ['Farmacia Carol', 'Farmacia Central', false], ['Pollos Victorina', 'Pollos Don Beto', false], ['supermercado', 'Súper La Esquina', false],
  ['Little Caesars', 'Arepera Venezolana (ejemplo)', false],
]));

test('¿el cliente nombró ese negocio? "litel sisar" sí; uno que nunca dijo, no', () => tabla(loNombraron, [
  ['La Sirena', ['En la sirena, quiero una barra de salami'], true], ['Little Caesars', ['una pisa de tre y medio de litel sisar'], true],
  ['Yulissa', ['un pica pollo de yulisa'], true], ['Pollos Victorina', ['comprame algo en victorina'], true],
  ['La Farmacia', ['compramelo en la farmacia'], true], ['Nacional', ['algo del nacional'], true],
  ['La Sirena', ['quiero una barra de salami'], false], ['Iberia', ['mandame un salami'], false], ['Jumbo', ['quiero un jugo'], false], ['unknown', ['quiero una barra'], false],
]));

test('el mismo lugar de compra dicho con más detalle', () => tabla(mismoLugar, [
  ['La Sirena', 'la sirena de la libertad', true], ['el colmado', 'el colmado de Juan', true], ['La Sirena', 'La Sirena y donde Yulissa', true],
  ['La Sirena', 'Yulissa', false], ['Colmado Juan', 'Colmado Pedro', false],
]));

test('el monto de la cita tiene que ser el que dijo, completo', () => {
  tabla(mismoMonto, [
    ['pago con mil', 'pago con un papel de mil', true], ['un papel de mil', 'devuelta de mil', true], ['mil quinientos pesos', 'no mas de mil quinientos', true],
    ['dos y medio', 'una pisa de do y medio', true], ['tres y medio', 'pizza de tre y medio', true], ['500 pesos', 'pago con 500', true],
    ['US$20', 'pago con US$20', true], ['1,500', 'RD$1500', true],
    ['pago con mil', 'pago con mil quinientos', false], ['pago con 200', 'son 20 pesos', false], ['pago con 1000', 'pago con 100', false],
    ['20 dólares', 'pago con 20', false],   // los dólares se los inventó
  ]);
  assert.deepEqual(numerosDichos('Quiero una pizza de tres y medio y media libra de queso, pago con 1,000 pesos'), ['tres y medio', '1000']);
  assert.deepEqual(numerosDichos('pago con 500 y 2 refrescos'), ['500', '2']);
});
