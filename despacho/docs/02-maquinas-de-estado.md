# 02 · Máquinas de estado

Las dos máquinas están **implementadas en la base** (`db/001_schema.sql`): la del pedido con la tabla `order_transitions` + `fn_transition_order`, y la del repartidor con `fn_set_rider_status`. El código del orquestador no puede saltarse estas reglas.

## 1. Pedido

```mermaid
stateDiagram-v2
  [*] --> draft: cliente escribe
  draft --> awaiting_customer_confirmation: resumen enviado (IA/sistema)
  awaiting_customer_confirmation --> draft: cliente pide cambios
  awaiting_customer_confirmation --> confirmed: botón del CLIENTE u operador (nunca la IA)
  confirmed --> dispatching
  dispatching --> assigned: fn_claim_offer (gana uno)
  dispatching --> no_rider: oleadas agotadas → alarma
  no_rider --> dispatching: reintento
  no_rider --> assigned: asignación manual
  assigned --> at_pickup: llegó al comercio
  assigned --> dispatching: el repartidor lo suelta / reasignación
  at_pickup --> picked_up: requiere monto final del ticket
  at_pickup --> dispatching: operador
  picked_up --> at_dropoff
  picked_up --> delivered
  at_dropoff --> delivered: asiento contable automático
  picked_up --> failed_delivery: solo humano
  at_dropoff --> failed_delivery: solo humano
  delivered --> closed: liquidado
  failed_delivery --> closed: devolución resuelta
  draft --> cancelled
  awaiting_customer_confirmation --> cancelled
  confirmed --> cancelled
  dispatching --> cancelled
  no_rider --> cancelled
  assigned --> cancelled: solo humano
  at_pickup --> cancelled: solo humano (p.ej. sin stock)
```

### Reglas clave (todas probadas)
| Regla | Por qué |
|---|---|
| `awaiting_customer_confirmation → confirmed` solo por `customer` u `operator`/`owner` | La IA jamás confirma un pedido "en nombre" del cliente |
| Al confirmar se congela la **foto económica** (`rider_share_bps`) | Cambiar comisiones mañana no reescribe lo de hoy |
| `picked_up` exige `product_amount_final_minor` | En súper o farmacia el precio real se conoce en caja; no se puede cobrar sin ese dato |
| Después de `picked_up` **no existe** `cancelled`, solo `failed_delivery` (humano) | El producto ya se pagó: hay que decidir qué pasa con ese dinero |
| `assigned → cancelled` solo humano | Hay alguien en camino; puede corresponder compensarlo |
| Al confirmar se congela la comisión vigente (60%) automáticamente | El repartidor sabe cuánto gana desde la oferta |
| Incidente `blocking` abierto → solo humanos pueden mover el pedido (o cancelarlo) | "Ante la duda, se congela" |
| `version` + `p_expected_version` | Dos operadores en el panel no se pisan |
| Cada cambio queda en `order_status_events` (quién, cuándo, por qué) | Auditoría |

### Tipos de pedido (multirubro)
| `kind` | Rubros | Producto | Particularidad |
|---|---|---|---|
| `catalog` | comida, tiendas | Precio de catálogo | `final = estimado` salvo que el repartidor reporte diferencia |
| `shopping` | súper, farmacia | Precio estimado o **tope** del cliente | Foto del ticket obligatoria al retirar; si supera el tope, se pregunta al cliente |
| `errand` | mandados | Presupuesto del cliente | Igual que `shopping`; el retiro puede ser una dirección libre |
| `parcel` | paquetería | No hay | Solo delivery; se cobra en origen o en destino |

## 2. Repartidor

```mermaid
stateDiagram-v2
  [*] --> off_shift
  off_shift --> available: "disponible" / botón → abre turno
  available --> busy: capacidad completa (auto)
  busy --> available: entrega o cancelación libera capacidad (auto)
  available --> paused: "pausa", "almorzando"
  paused --> available
  available --> unconfirmed: sin señales > 45 min o mensaje ambiguo
  busy --> unconfirmed: idem, sin pedido activo
  unconfirmed --> available: responde al chequeo / acepta una oferta
  unconfirmed --> off_shift: "terminé" o fin de horario + confirmación
  available --> off_shift: solo sin pedidos activos → turno en 'closing'
  paused --> off_shift
  off_shift --> suspended: operador
  available --> suspended: operador
  suspended --> off_shift: operador
```

### Detectar el estado por lenguaje natural
El agente del repartidor clasifica cada mensaje en `{intent, confidence}`:

| Ejemplos | Intent | Acción |
|---|---|---|
| "disponible", "ya estoy", "listo pa' lo que salga", "activo" | `go_available` | Si confianza ≥ 0,90 → `fn_set_rider_status(…,'nlu',conf)` |
| "me voy a almorzar", "dame 20" | `pause` | Igual |
| "ya me retiro", "cierro por hoy", "fin" | `go_off_shift` | **Siempre** se confirma con botones: libera el turno y dispara la liquidación |
| "ya casi", "ahí voy", "ok" sin contexto | `ambiguous` | Pregunta con botones **[Disponible] [Ocupado] [Pausa] [Terminé]** |
| Botones y comandos exactos (`/on`, `/off`, `/pausa`) | — | Se aplican directo (`source = 'button'` o `'command'`) |

La base **rechaza** un cambio por NLU con confianza < 0,90 (`RIDER_NLU_LOW_CONFIDENCE`) y la salida de turno con pedidos activos (`RIDER_HAS_ACTIVE_ORDERS`). Si el modelo "cree" algo con poca seguridad, no pasa.

### Turno
- Pasar a disponible desde `off_shift` abre un `shift` (máximo uno abierto por repartidor; lo garantiza un índice único).
- Pasar a `off_shift` lo deja en `closing`. El dueño liquida con `fn_settle_shift` (ver [03-contabilidad](03-contabilidad.md)).
- Si queda diferencia, el turno sigue en `closing`, el saldo queda como deuda y se abre un incidente crítico.

## 3. Oferta

`sent → won | lost | rejected | expired | cancelled`. Solo `fn_claim_offer` produce `won`, y como máximo **una por pedido**.
