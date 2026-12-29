# 00 — Contexto de Synapptica

> Documento vivo. Separar siempre **hechos confirmados** de **supuestos por validar**.
> Última actualización: 2026-12-15.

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
| H5 | Run-rate ≈ 1,807 USD/mes (2026-11-23 → 2026-12-14), 100 % OnDemand; sin datos de costo del 2026-10-02 al 2026-11-22. | Snapshot 2026-12-15, ADR-0002 |
| H6 | Qmatic BCR se migró de `brazilsouth` a `eastus2` (~nov 2026); quedaron restos en Brasil. | Inventario |
| H7 | `vm-synapptica-prod` aloja la base de datos SQL Server, con días pico (p. ej., los martes). | CTO, 2026-12-16 |
| H8 | **Punto País** sale en enero 2027: más de 3,000 citas/día en Qmatic BCR; meta en unos meses de más de 8,000 tiquetes móviles/día con 110 sucursales. `vm-frontend` es parte de ese flujo. | CTO, 2026-12-16 |
| H9 | El tiquete móvil y las citas de BCR pasan por `vm-api-gw` (Front Door → puertos 9090 y 3002). | CTO, 2026-12-16; `nsg-perimetro` |
| H10 | Beneficios de partner sin usar: crédito de Azure de 30,000 USD (FAM Build & Publish Premium, vence 4 nov) y 18 licencias de Visual Studio Enterprise. | Partner Center, 2026-12-29 |
| H3 | Organización de GitHub: `synappticacr`. Repos conocidos: `voz-en-accion`, `bcr-citas-web`, `counterCajaAnde`, `orchestra-counter` (fork). | GitHub |

## Supuestos por validar
| # | Supuesto | Cómo validar |
|---|---|---|
| S1 | Synapptica opera desde Costa Rica (sufijo `cr` de la organización). | Cuestionario CTO |
| S2 ✅ | Hay cargas para clientes del sector financiero/cooperativo (nombres de repos: `bcr-citas-web`, `counterCajaAnde`), lo que puede implicar requisitos regulatorios, de residencia de datos y de auditoría. | Cuestionario CTO + tags/RG en snapshot |
| S3 ✅ | Existe al menos una solución de gestión de filas/turnos (`orchestra-counter`, `counterCajaAnde`, `bcr-citas-web`). | Cuestionario CTO |
| S4 | Las cargas son mayormente web/API + bases de datos administradas. | Snapshot (inventario) |
| S5 ✅ | No hay práctica FinOps formal (presupuestos, etiquetado, revisión mensual). | Snapshot (presupuestos, tags) |

## Mapa de cargas de trabajo
_Se completa tras el snapshot y el cuestionario._

| Carga / producto | Cliente | Ambiente | Suscripción / RG | Servicios Azure | USD/mes | Dueño |
|---|---|---|---|---|---|---|
| Qmatic Orchestra | BCR | Prod | Synapptica-Qmatic / `rg-qmatic-bcr-eus2`, `rg-qmatic-bcr-prod` (AFD, ACS) | 4 VMs, PostgreSQL en VM, NAT GW, Front Door + WAF | 913 | ? |
| Synappsis / Aplicantes / Kontena / Jenkins | Interno | Prod | `rg-synapptica-prod` | VM Windows + SQL Server Developer | 358 | ? |
| Voz en Acción | BCR | Prod | `rg-voz-bcr-eus2` | Container Apps, PostgreSQL Flexible, ACR | 215 | ? |
| Orchestra / Ticket Mobile | QA (incl. Caja de ANDE) | QA | `rg-orchestra`, `orchestra` | 2 VMs Windows con encendido/apagado programado | 172 | ? |
| SaaS Accelerator | BCR | Prod | `rg-bcr-syn` | App Service B1, SQL DB S0 | 85 | ? |
| Portal Synapptica | Interno | Prod | `portal-synapptica` | VM Linux | 64 | ? |
| Citas | BCR | Cert | `rg-citas-cert` | Static Web App Free | 0 | ? |

## Línea base de costos
_Se completa tras el snapshot._

| Métrica | Valor |
|---|---|
| Costo mensual (run-rate estable) | ≈ 1,807 USD |
| Tendencia | No calculable: hay un hueco de datos de oct a nov (P1) |
| % cubierto por reservas / savings plans | 0 % |
| % de recursos etiquetados | 16 % |
| Top 3 servicios por costo | VMs 52 %, Front Door 14 %, red 9 % |

## Bitácora
| Fecha | Evento |
|---|---|
| 2026-12-04 | Creación del repositorio, metodología, recolector y solicitud de accesos. |
| 2026-12-29 | Ejecutado: A-03 (alertas, presupuesto, anomalías) y A-02 capa 1 (vaults LRS inmutables y backup de 5 VMs). Beneficios de partner: crédito de 30,000 USD sin canjear y 18 licencias VS Enterprise sin asignar (docs/05). ADR-0005. |
| 2026-12-29 | CTO aprueba iniciar la fase 0. I-1: IPs de administración variables (casas) → A-01 se rediseña (JIT o Bastion). I-3: `soporte@` y correo del CTO. I-6: ventana 20:00 CR. |
| 2026-12-22 | Backup de BCR detallado (A-02 en `fase-0.md`): dos capas (VM + PostgreSQL con WAL), costo recalculado con precios vigentes ≈ 54 USD/mes (rango 40–91). Ahorro neto ≈ 385 USD/mes. |
| 2026-12-16 | P2 respondida (H9): `vm-api-gw` es crítica para Punto País. Nuevas A-45 (segunda instancia D2as_v5 y salida de Dv3) y A-46 (validar `X-Azure-FDID`). |
| 2026-12-16 | Por H7 y H8: `vm-synapptica-prod` y toda la cadena de Qmatic BCR quedan sin serie B y sin reducción hasta medir Punto País (ADR-0004). Ahorro neto ≈ 394 USD/mes + palancas condicionadas. |
| 2026-12-16 | Detalle de la fase 0 (`plan-accion/fase-0.md`). Bases de datos de clientes fuera de la serie B (A-20 → D2as_v5; A-26 → General Purpose + reserva). Ahorro neto ajustado a ≈ 763 USD/mes. |
| 2026-12-15 | Diagnóstico y plan de acción publicados (ahorro neto ≈ 800 USD/mes). ADR-0002 y ADR-0003. |
| 2026-12-15 | Primer snapshot: 5 suscripciones PAYG, 154 recursos (152 en Synapptica-Qmatic), costo solo desde 2026-08, run-rate ~55–65 USD/día. Sin lectura de reservas/savings plans. |
