# Despacho multirubro por WhatsApp

Plataforma de despacho (comida, farmacia, súper, mandados, paquetería) operada por WhatsApp Business, con IA que **no inventa**, asignación sin dobles tomas, audios validados, contabilidad blindada y panel privado del dueño.

| Archivo | Contenido |
|---|---|
| [docs/01-arquitectura.md](docs/01-arquitectura.md) | Stack, componentes, webhooks y eventos, despacho, audio, anti-alucinación, alarmas |
| [docs/02-maquinas-de-estado.md](docs/02-maquinas-de-estado.md) | Pedido, repartidor y ofertas |
| [docs/03-contabilidad.md](docs/03-contabilidad.md) | Cuentas, asientos, ejemplo numérico, cierre de turno |
| [db/001_schema.sql](db/001_schema.sql) | Esquema Postgres/Supabase con las reglas dentro de la base |
| [db/tests/](db/tests) | Pruebas: flujo completo, **carrera real de 2 aceptaciones**, blindaje contable, cierre con diferencia |

## Probar el esquema en local
```bash
cd despacho/db/tests
PGHOST=localhost PGPORT=5432 ./run.sh
```
En Supabase: SQL Editor → pegar `db/001_schema.sql` → Run (se puede ejecutar varias veces sin romper nada). **No** ejecutes `tests/00_supabase_stub.sql` en Supabase: es solo para pruebas locales.

## Defaults asumidos (cámbialos respondiendo las preguntas)
| Tema | Default |
|---|---|
| WhatsApp | Cloud API directa de Meta; **2 números**: clientes y repartidores |
| Pagos | Efectivo **y** transferencia (también mixto), en una sola moneda (`settings.currency`) |
| Comercio | Por comercio: el repartidor paga en caja, el comercio fía a la casa o el cliente paga directo |
| Comisión | % del delivery para el repartidor (70%), versionado y congelado por pedido; propina 100% al repartidor |
| Stack | Cloudflare Workers + Queues + Durable Objects, Supabase, Gemini (adaptador), STT con confianza por palabra |
| Panel | PWA privada con Supabase Auth + MFA; solo lectura por RLS, escrituras vía Worker |
| Capacidad | 1 pedido simultáneo por repartidor (configurable hasta 4) |
| Ofertas | Oleadas 3 → 5 → todos, de 60 s cada una; gana el primero que acepta |

## Plan
- **Fase 1 (esta entrega):** arquitectura, esquema SQL probado, máquinas de estado, flujo de eventos.
- **Fase 2:** prompts maestros (cliente, repartidor, auditoría) + esquemas JSON estrictos + parser de números en español + matriz de confirmaciones.
- **Fase 3:** Worker (webhook firmado, colas, `ConversationActor`, `OrderDispatcher`), integración con WhatsApp y STT, y esqueleto del panel (saldos, pagos pendientes, ganancias, auditoría de audios, alarma sonora).
- **Fase 4:** piloto con 2–3 comercios y 3–5 repartidores, mini PWA del repartidor con GPS, conciliación bancaria.
