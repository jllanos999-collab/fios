# Despacho multirubro por WhatsApp · República Dominicana

Plataforma de despacho (comida, farmacia, súper, mandados, paquetería) por WhatsApp, con IA que **no inventa**, asignación sin dobles tomas, audios verificados, contabilidad blindada en **RD$ y US$** y panel privado del dueño.

| Archivo | Contenido |
|---|---|
| [docs/01-arquitectura.md](docs/01-arquitectura.md) | Stack, un solo número, eventos, despacho, audio, escalamiento |
| [docs/02-maquinas-de-estado.md](docs/02-maquinas-de-estado.md) | Pedido, repartidor y ofertas |
| [docs/03-contabilidad.md](docs/03-contabilidad.md) | Dos monedas, pago al comercio, ejemplo completo, cierre de turno |
| [docs/04-ia.md](docs/04-ia.md) | Prompts, esquemas, guardas y evaluación con Gemini |
| [db/001_schema.sql](db/001_schema.sql) | Esquema Postgres/Supabase con las reglas dentro de la base |
| [docs/05-puesta-en-marcha.md](docs/05-puesta-en-marcha.md) | **Paso a paso:** Supabase, Cloudflare, primer usuario dueño, APK, Meta |
| [db/002_orquestador.sql](db/002_orquestador.sql) | Funciones del orquestador: catálogo, ranking por rondas, tablero, ajustes |
| [db/tests/](db/tests) | Flujo completo RD, **carrera real de dos aceptaciones**, blindaje, cierre por moneda |
| [ia/](ia) | Prompts, esquemas JSON, parser de montos, guardas, pruebas y evaluador |
| [servidor/](servidor) | Orquestador, agentes, botones, despacho, API del panel, Worker de Cloudflare y servidor local |
| [panel/](panel) | Panel del dueño (web y app de Android) con alarma sonora |
| [apk/](apk) | App de Android: abre el panel publicado (siempre el último), firma fija, prueba y publicación |

## Decisiones vigentes
| Tema | Decisión |
|---|---|
| País y monedas | República Dominicana · RD$ y US$ · tasa del día fijada por el dueño y congelada en cada cobro |
| Pago al comercio | El repartidor paga con sus fondos (antes o después de entregar); si no puede, el dueño transfiere |
| Comisión | 60% del delivery para el repartidor (configurable y versionado); propina 100% al repartidor |
| Canal | WhatsApp Cloud API de Meta con **un solo número** |
| Escala | ~30–50 pedidos/día, ~6 repartidores · ofertas: top 2 durante 45 s → todos durante 45 s → si nadie: alarma y nueva ronda apenas alguien se libera |
| Catálogos | Los carga el dueño desde el panel |
| Delivery | **Por distancia**, definida por el dueño en el panel: base con km incluidos + RD$/km extra, mínimo, cobertura máxima, factor de calles y redondeo. Cada pedido guarda su cotización |
| Stack | Cloudflare Worker + Durable Objects, Supabase, Gemini (adaptadores `LLM`, `STT` y `Canal`) |

## Probar
```bash
cd despacho/db/tests && PGHOST=... PGPORT=... ./run.sh    # base de datos (Postgres local)
cd despacho/ia && npm test                                # guardas y parser
cd despacho/ia && GEMINI_API_KEY=... npm run eval         # prompts contra Gemini real
cd despacho/servidor && npm install && npm test          # orquestador de punta a punta + API (Postgres local)
cd despacho/servidor && npm run dev                      # panel en http://127.0.0.1:8787 (los mensajes se mandan con curl, ver dev/servidor-local.mjs)
```
Todo esto corre solo en GitHub Actions al subir cambios (**Actions → Despacho · pruebas y evaluación IA**).
En Supabase: SQL Editor → pegar `db/001_schema.sql` y luego `db/002_orquestador.sql` → Run (se pueden repetir sin romper nada). **No** ejecutes `tests/00_supabase_stub.sql` ni `servidor/dev/semilla.sql` allí.

## Plan
- ✅ **Fase 1:** arquitectura, esquema SQL probado, máquinas de estado, eventos.
- ✅ **Fase 2:** prompts maestros, esquemas JSON estrictos, parser de montos RD, guardas probadas, evaluador para Gemini.
- ✅ **Fase 3:** orquestador (cliente con herramientas, repartidor, botones, audio con doble escucha), despacho por oleadas y rondas, Worker con Durable Objects, API privada, **panel** (tablero, pedidos, repartidores, liquidación, catálogo, cuentas, tarifa/tasa/comisión, auditoría IA, alarma sonora), APK y publicación con un clic.
- ✅ **Publicado** en Supabase + Cloudflare ([guía](docs/05-puesta-en-marcha.md)).
- ⏭ **Fase 4:** piloto real con WhatsApp Cloud API, plantillas aprobadas por Meta y conciliación de transferencias.
