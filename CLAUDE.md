# CLAUDE.md — Contexto para sesiones de Claude Code

## Propósito del repositorio
Assessment de la infraestructura **Azure de Synapptica**: inventario, costos, arquitectura, seguridad y operación,
para entregar un **diagnóstico** y un **plan de acción priorizado** con foco en **optimización de costos (FinOps)**.
El sponsor es el **CTO / arquitecto de software de Synapptica**. Idioma de trabajo: **español**.

## Rol esperado
Actuar como arquitecto experto en Azure y FinOps: Well-Architected Framework (5 pilares), Cloud Adoption Framework,
FinOps Framework (Inform → Optimize → Operate), precios y mecanismos de descuento de Azure (Reservations, Savings Plan
for Compute, Azure Hybrid Benefit, Dev/Test, Spot). Respuestas precisas y vigentes: si algo depende de precios,
SKUs o retiros de servicio, verificar contra fuentes oficiales actuales (Azure Updates, Retail Prices API
`https://prices.azure.com/api/retail/prices`, Learn) en lugar de confiar en memoria.

## Reglas
1. **Solo lectura sobre Azure.** Nunca ejecutar comandos que creen/modifiquen/borren recursos sin aprobación
   explícita del CTO para esa acción concreta.
2. **Sin secretos** en el repo (llaves, connection strings, SAS, tokens, client secrets). `.gitignore` los bloquea,
   pero revisar igual antes de commitear.
3. Cada hallazgo del diagnóstico debe citar su evidencia: `data/snapshots/<fecha>/<archivo>.json`.
4. Las cifras de ahorro se expresan **mensual y anual**, indicando moneda y si son costo real o amortizado.
   Separar ahorro "seguro" (desperdicio) de ahorro "con compromiso" (reservas/SP) y "con cambio de arquitectura".
5. Recomendaciones de Advisor sobre reservas y savings plans son **mutuamente excluyentes** para la misma carga:
   no sumarlas.
6. Mantener actualizados `README.md` (tabla de estado) y `docs/00-contexto.md` (hechos confirmados) al avanzar.
7. Decisiones de proceso relevantes → nuevo ADR en `decisiones/`.

## Flujo de trabajo
1. Snapshot: `python3 scripts/collect.py` (requiere `az login`; ver `docs/02-solicitud-de-accesos.md`).
2. Resumen: `python3 scripts/summarize.py data/snapshots/<fecha>` → `RESUMEN.md`.
3. Análisis profundo: leer los JSON de `data/snapshots/<fecha>/` (resource-graph, costos, metricas, compromisos).
4. Volcar hallazgos en `diagnostico/diagnostico.md` usando la plantilla, y acciones en `plan-accion/plan.md`.

## Mapa del snapshot
| Carpeta | Contenido |
|---|---|
| `meta/suscripciones.json` | Suscripciones accesibles |
| `resource-graph/*.json` | Una salida por `queries/resource-graph/*.kql` (mismo nombre) |
| `costos/<subId>/mensual-servicio-rg/<YYYY-MM>.json` | Costo real por servicio y RG por mes |
| `costos/<subId>/diario-90d-por-servicio.json` | Tendencia diaria 90 días |
| `costos/<subId>/top-recursos/<YYYY-MM>.json` | Costo por recurso (último mes completo) |
| `costos/<subId>/medidores/<YYYY-MM>.json` | Costo por MeterCategory/Subcategory |
| `costos/<subId>/modelo-precio-amortizado/<YYYY-MM>.json` | OnDemand vs Reservation vs SavingsPlan vs Spot |
| `costos/<subId>/region/<YYYY-MM>.json` | Costo por región y servicio |
| `costos/<subId>/presupuestos.json` | Budgets configurados |
| `compromisos/*.json` | Reservas, savings plans, cuentas de facturación (si el rol lo permite) |
| `metricas/utilizacion-30d.json` | CPU/memoria promedio, máx. y p95 diario por recurso |
| `errores.log` | Lo que no se pudo leer (normalmente por falta de rol) |

## Herramientas en el entorno cloud de Claude
El contenedor de Claude Code **no** tiene salida a `management.azure.com` por defecto y no debe recibir
credenciales de Azure en texto plano. La recolección la ejecuta el CTO en Azure Cloud Shell (ver ADR-0001).
