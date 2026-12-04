# Plan de acción — Optimización de la infraestructura Azure de Synapptica

> **Estado:** plantilla. Se construye a partir de `diagnostico/diagnostico.md`.

## Resumen
| Horizonte | Acciones | Ahorro mensual est. | Esfuerzo total |
|---|---|---|---|
| 0–30 días (quick wins) | | | |
| 30–90 días | | | |
| 90–180 días (estructural) | | | |

## Backlog priorizado

| ID | Acción | Hallazgo(s) | Ahorro mensual est. | Esfuerzo (S/M/L) | Riesgo | Reversible | Responsable | Fecha objetivo | Estado |
|---|---|---|---|---|---|---|---|---|---|
| A-001 | | F-001 | | | | | | | Pendiente |

## Secuencia recomendada
1. **Eliminar desperdicio** (huérfanos, planes vacíos, VMs detenidas sin desasignar).
2. **Gobierno mínimo**: etiquetas obligatorias, budgets y alertas de anomalías, exportación FOCUS.
3. **Rightsizing y scheduling** de no-producción.
4. **Tarifa**: Azure Hybrid Benefit, Dev/Test, y luego reservas / savings plan sobre la base ya optimizada.
5. **Arquitectura**: consolidación, serverless/PaaS, revisión de red y monitoreo.

## Riesgos y mitigaciones del plan
| Riesgo | Mitigación |
|---|---|
| Borrar un recurso que sí se usaba | Etiquetar `candidato-eliminacion`, esperar 14 días, snapshot/backup previo, luego eliminar. |
| Sobrecompra de compromisos | Cubrir solo la línea base, empezar con 1 año, revisión mensual de utilización. |
