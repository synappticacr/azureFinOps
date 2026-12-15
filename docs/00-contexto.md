# 00 — Contexto de Synapptica

> Documento vivo. Separar siempre **hechos confirmados** de **supuestos por validar**.
> Última actualización: 2026-12-04.

## Objetivo del assessment
1. Tener visibilidad completa de la infraestructura Azure actual (qué hay, dónde, cuánto cuesta, quién lo usa).
2. Diagnosticar desperdicio, riesgos y deuda técnica de infraestructura.
3. Entregar un plan de acción priorizado (quick wins → mediano plazo → estructural) con ahorro estimado.
4. Dejar instalada una práctica FinOps continua (presupuestos, alertas, etiquetado, revisión mensual).

## Hechos confirmados
| # | Hecho | Fuente |
|---|---|---|
| H1 | Sponsor: CTO de Synapptica, que también cumple el rol de arquitecto de software. | Conversación inicial |
| H2 | La infraestructura cloud principal de Synapptica está en Microsoft Azure. | Conversación inicial |
| H4 | 5 suscripciones Pay-As-You-Go; prácticamente todo el gasto y recursos están en `Synapptica-Qmatic`. Regiones: eastus2, westus2, brazilsouth, northcentralus. | Snapshot 2026-12-15 |
| H3 | Organización de GitHub: `synappticacr`. Repos conocidos: `voz-en-accion`, `bcr-citas-web`, `counterCajaAnde`, `orchestra-counter` (fork). | GitHub |

## Supuestos por validar
| # | Supuesto | Cómo validar |
|---|---|---|
| S1 | Synapptica opera desde Costa Rica (sufijo `cr` de la organización). | Cuestionario CTO |
| S2 | Hay cargas para clientes del sector financiero/cooperativo (nombres de repos: `bcr-citas-web`, `counterCajaAnde`), lo que puede implicar requisitos regulatorios, de residencia de datos y de auditoría. | Cuestionario CTO + tags/RG en snapshot |
| S3 | Existe al menos una solución de gestión de filas/turnos (`orchestra-counter`, `counterCajaAnde`, `bcr-citas-web`). | Cuestionario CTO |
| S4 | Las cargas son mayormente web/API + bases de datos administradas. | Snapshot (inventario) |
| S5 | No hay práctica FinOps formal (presupuestos, etiquetado, revisión mensual). | Snapshot (presupuestos, tags) |

## Mapa de cargas de trabajo
_Se completa tras el snapshot y el cuestionario._

| Carga / producto | Cliente | Ambiente | Suscripción / RG | Servicios Azure | Criticidad | Dueño |
|---|---|---|---|---|---|---|
| | | | | | | |

## Línea base de costos
_Se completa tras el snapshot._

| Métrica | Valor |
|---|---|
| Costo mensual promedio (últimos 3 meses) | |
| Tendencia (crecimiento mensual) | |
| % cubierto por reservas / savings plans | |
| % de recursos etiquetados | |
| Top 3 servicios por costo | |

## Bitácora
| Fecha | Evento |
|---|---|
| 2026-12-04 | Creación del repositorio, metodología, recolector y solicitud de accesos. |
| 2026-12-15 | Primer snapshot: 5 suscripciones PAYG, 154 recursos (152 en Synapptica-Qmatic), costo solo desde 2026-08, run-rate ~55–65 USD/día. Sin lectura de reservas/savings plans. |
