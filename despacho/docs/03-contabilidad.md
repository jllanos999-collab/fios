# 03 · Contabilidad blindada (RD$ y US$) y cierre de jornada

## 1. Principios
1. **Enteros en centavos**, en las dos monedas. Nunca decimales flotantes.
2. **Cuatro dueños del dinero que nunca se mezclan:** producto (del comercio), delivery del dueño (única ganancia de la casa), delivery del repartidor (**60%**), propina (100% del repartidor).
3. **Partida doble que cuadra por moneda:** cada asiento suma cero en RD$ y suma cero en US$ por separado. Lo registrado no se edita: se reversa.
4. **Blindaje por componente:** el producto tiene prohibido llegar a la cuenta de ganancia (lo impide un trigger; probado).
5. **Tasa congelada:** cada cobro en otra moneda guarda la tasa del momento (`fx_rates`, la fija el dueño cada día). Si mañana cambia la tasa, lo de hoy no se recalcula.
6. La IA no aporta números: el ticket, los cobros y los pagos se confirman con botones y se calculan en la base.

## 2. Monedas
- Cada pedido tiene **una moneda de precio** (normalmente RD$; el catálogo puede tener ítems en US$).
- El cliente puede pagar en **cualquier combinación**: RD$, US$, efectivo o transferencia, con **vuelto** en la otra moneda. El vuelto es un cobro negativo en efectivo.
- Cada cobro guarda `rate_usd_to_dop` y su `equivalent_minor` en la moneda del pedido. La suma de equivalentes debe ser exactamente producto + delivery + propina; solo se tolera 1 centavo por redondeo de conversión.
- Los saldos de cada repartidor se muestran **por moneda**: "Ana debe US$15 y la casa le debe RD$392.50". El dueño puede compensarlos a una tasa explícita con `fn_fx_convert_rider`, que queda registrado. Nunca se hace solo.

## 3. Pago al comercio (tu caso)
El producto **siempre** queda como deuda con el comercio al entregar. Quién le paga y cuándo es un evento aparte:

| Situación | Cómo se registra | Efecto |
|---|---|---|
| El repartidor paga en caja **antes** de entregar | Botón "Ya le pagué al comercio" → `fn_record_merchant_payment(payer='rider')` | El comercio queda saldado; la casa le debe ese monto al repartidor |
| El repartidor paga **después** de entregar | Igual, cuando lo haga | Hasta entonces aparece en **"Comercios pendientes"** del panel |
| El repartidor no puede pagar | El dueño transfiere → `fn_record_merchant_payment(payer='owner', 'transfer', ref)` | El comercio queda saldado; el repartidor sigue debiendo lo que cobró |

Bloqueos probados:
- No se puede pagar más de lo que vale el producto del pedido (`MERCHANT_OVERPAY`).
- Solo el repartidor del pedido puede registrar que pagó.
- Al cierre del turno, cualquier comercio sin pagar abre un aviso `merchant_unpaid`.

## 4. Cuentas
| Cuenta | Positivo | Negativo |
|---|---|---|
| `rider_position` (por repartidor y moneda) | El repartidor debe | La casa le debe |
| `merchant_payable` (por comercio y moneda) | Se le pagó por adelantado | **Se le debe** |
| `fx_position` (por moneda) | — | Puente de cambio: dólares recibidos que valen X pesos |
| `transfers_pending` | Transferencias de clientes por conciliar | — |
| `house_cash` / `house_bank` (por moneda) | Dinero de la casa | — |
| `owner_delivery_revenue` | — | **Ganancia del dueño** |

## 5. Ejemplo probado de punta a punta (`db/tests`)
Tasa 59.50. Pedido P-1001: 2 × ¼ pollo = **RD$700**, delivery **RD$150**, total **RD$850**. Carla paga con **US$15** (= RD$892.50) y recibe **RD$42.50** de vuelto. Ana paga los RD$700 en caja **antes** de entregar.

| Movimiento | US$ | RD$ |
|---|---|---|
| Ana cobra | Ana debe +15.00 | |
| Ana da vuelto con su dinero | | casa le debe 42.50 |
| Ana pagó el pollo en caja | | casa le debe 700.00 |
| Su 60% del delivery | | casa le debe 90.00 |
| **Saldo de Ana por P-1001** | **debe US$15.00** | **se le deben RD$832.50** |
| Ganancia del dueño (40%) | | **RD$60.00** |

Comprobación: la casa recibe US$15 (RD$892.50) y le devuelve RD$832.50 a Ana → le quedan RD$60, exactamente su 40%.

Pedido P-1002 (farmacia): producto RD$400 + delivery RD$100. Ana cobra RD$500 y **no** le paga a la farmacia → el panel lo muestra pendiente → el dueño transfiere RD$400 (ref BHD-778812).

**Cierre de Ana:** entrega **US$15** (saldo USD = 0) y la casa le paga **RD$392.50** (= 832.50 − 400 de la farmacia que cobró sin pagar − 40 del delivery de P-1002 que es de la casa) → turno `settled`.

## 6. Cierre de turno
1. "Terminé" → **siempre** botón de confirmación → solo sin pedidos activos → turno en `closing`.
2. El sistema envía a ambos el detalle por moneda: cobros, vueltos, pagos a comercios, comisiones, propinas, adelantos, comercios pendientes y **saldo final**.
3. El dueño registra lo que **realmente** recibió o pagó, moneda por moneda: `fn_settle_shift(turno, 'USD'|'DOP', monto, 'cash'|'transfer', dueño)`.
4. Si cuadra → se cierra. Si no → solo se contabiliza lo real, la diferencia queda como deuda y se abre un incidente crítico. **Nada se ajusta solo.**

## 7. Tarifa de delivery por distancia
La define **solo el dueño** desde el panel (`fn_set_delivery_tariff`). Cada cambio es una versión nueva; los pedidos anteriores conservan su cotización (`orders.delivery_quote`).

```
km      = distancia en línea recta × factor de calles (1.35 por defecto)
tarifa  = máx(mínimo, base + máx(0, km − km_incluidos) × precio_por_km), redondeada hacia arriba (RD$25)
km > máximo de cobertura → no se cotiza: pasa a un humano
```
Ejemplo probado, con base RD$100 que incluye 2 km, RD$30/km extra y redondeo a RD$25. De Zona Colonial a Naco: 4.75 km en línea recta → 6.41 km por calle → 100 + 4.41 × 30 = 232.30 → **RD$250**. Se puede definir una tarifa general y otras por rubro (por ejemplo, paquetería). Sin tarifa definida, el sistema no inventa una: avisa `TARIFF_MISSING`.

Cuando conectemos un servicio de mapas, el factor de calles se reemplaza por la distancia real de ruta sin cambiar nada más.

## 8. Lo que ve el dueño
- `v_rider_balances`: cuánto debe o se le debe a cada repartidor, por moneda.
- `v_merchant_payables` y `v_merchant_pending_orders`: qué cadenas tienen pagos pendientes y por cuáles pedidos.
- `v_daily_delivery_revenue`: ganancia del dueño, ganancia de repartidores, propinas y producto que solo pasó por la casa, por día (hora de Santo Domingo) y moneda.
- `incidents`: diferencias de caja y comercios sin pagar.
