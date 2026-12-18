# 03 · Contabilidad blindada y cierre de jornada

## 1. Principios
1. **Enteros en unidad mínima** (centavos). Nunca decimales flotantes.
2. **Cuatro dueños del dinero que nunca se mezclan:**
   - **Producto** → del comercio (o reembolso del repartidor si pagó en caja).
   - **Delivery, parte del dueño** → única ganancia de la casa.
   - **Delivery, parte del repartidor** → del repartidor.
   - **Propina** → 100% del repartidor.
3. **Partida doble:** todo asiento suma cero (trigger diferido). Lo inmutable no se edita: se **reversa** (`fn_reverse_entry`).
4. **Blindaje por componente:** cada línea declara su componente (`product`, `delivery_fee_owner`…) y un trigger verifica que ese componente pueda tocar esa cuenta. **El componente `product` no puede llegar a `owner_delivery_revenue`.** Probado: el intento falla con `LEDGER_RULE`.
5. La IA **no aporta números**. Montos de catálogo, ticket confirmado, tarifa y porcentaje salen de la base o de la foto económica del pedido.

## 2. Cuentas
| Cuenta | Saldo positivo (debe) significa | Saldo negativo (haber) significa |
|---|---|---|
| `rider_position` (una por repartidor) | El repartidor **le debe** a la casa | La casa **le debe** al repartidor |
| `merchant_payable` (una por comercio) | — | La casa le debe al comercio |
| `transfers_pending` | Transferencias de clientes por conciliar | — |
| `house_cash` / `house_bank` | Dinero de la casa | — |
| `owner_delivery_revenue` | — | Ganancia del dueño |
| `adjustments` | Ajustes manuales (con motivo, solo el dueño) | |

## 3. Asiento de entrega (automático al pasar a `delivered`)
Datos: P = producto final, F = delivery, T = propina, r = % del repartidor (congelado), C = efectivo cobrado, X = transferencia; con **C + X = P + F + T** (si no, `COLLECTION_MISMATCH`).

| Línea | Cuenta | Monto |
|---|---|---|
| collection | rider_position | +C |
| collection | transfers_pending | +X |
| product | rider_position *(si pagó en caja)* **o** merchant_payable *(si el comercio fía)* | −P |
| delivery_fee_owner | owner_delivery_revenue | −(F − round(F·r)) |
| delivery_fee_rider | rider_position | −round(F·r) |
| tip | rider_position | −T |

### Ejemplo probado (`db/tests`)
Pedido de 2 × ¼ pollo = **13,00**, delivery **3,00**, propina **0,50**, todo en efectivo, comisión del repartidor 70%. Ana paga el pollo en caja con su dinero.

| | Monto |
|---|---|
| Ana cobra al cliente | +16,50 |
| Se le reconoce el pollo que pagó en caja | −13,00 |
| Su 70% del delivery | −2,10 |
| Su propina | −0,50 |
| **Ana le debe a la casa** | **0,90** (= 30% del delivery) |
| Ganancia del dueño | 0,90 |
| Producto que solo "pasó" por la casa | 13,00 (nunca se contó como ganancia) |

## 4. Otros movimientos
| Operación | Función | Efecto |
|---|---|---|
| Adelanto al repartidor | `fn_cash_advance` | rider_position +A / house_cash −A |
| Pago a un comercio | `fn_pay_merchant` | merchant_payable +M / house_bank −M |
| Conciliar transferencias | (Fase 3) | house_bank +X / transfers_pending −X |
| Corrección | `fn_reverse_entry` + asiento nuevo | Nunca se edita una línea |

## 5. Cierre de turno
1. El repartidor dice "terminé" → se confirma con botones → `off_shift` (solo sin pedidos activos) → el turno pasa a `closing`.
2. El sistema le manda **a él y al dueño** el detalle: pedidos, cobrado, pagado en caja, comisiones, propinas, adelantos y **saldo final**.
3. El dueño registra lo que **realmente** recibió o pagó: `fn_settle_shift(turno, monto, 'cash'|'transfer', dueño)`.
4. Si cuadra → `settled`. Si no → se contabiliza **solo lo real**, la diferencia queda como saldo pendiente y se abre un incidente crítico. **Nada se ajusta solo.**

Ejemplo probado: Ana debía 0,90 + 2,00 de adelanto = **2,90**; entregó **2,80** → queda debiendo **0,10**, con incidente `cash_discrepancy`.

## 6. Lo que ve el dueño (vistas)
- `v_rider_balances`: cuánto debe cada repartidor (+) o cuánto hay que pagarle (−).
- `v_merchant_payables`: qué cadenas tienen pagos pendientes.
- `v_daily_delivery_revenue`: ganancia del dueño, ganancias de repartidores, propinas y producto que solo pasó por la casa, por día.
- `v_rider_stats_30d`: base del ranking de despacho.

## 7. Pendiente de tu respuesta
El **modelo de comisión** (porcentaje fijo, monto fijo por pedido, por km o por rubro) y si hay **cargo de servicio** al cliente además del delivery. El esquema ya soporta porcentaje por rubro o por repartidor (`commission_rules`). Un monto fijo se agrega sin romper nada.
