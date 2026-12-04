# 04 — Palancas de optimización de costos por servicio

Checklist que se contrasta contra el snapshot. Columna **Dataset** = archivo en `data/snapshots/<fecha>/`.
Los porcentajes de descuento son los "hasta X%" publicados por Microsoft; el ahorro real se calcula con los
datos de costos y precios vigentes (Retail Prices API).

## 1. Desperdicio (ahorro inmediato, riesgo bajo)
| Palanca | Señal | Dataset |
|---|---|---|
| Eliminar discos no conectados (previo snapshot si hay duda) | `diskState = Unattached` | `resource-graph/discos-huerfanos.json` |
| Depurar snapshots antiguos / pasar a incrementales | > 90 días | `resource-graph/snapshots-antiguos.json` |
| Liberar IPs públicas sin asociar | sin `ipConfiguration` | `resource-graph/ips-publicas-sin-asociar.json` |
| Desasignar VMs "Stopped" (siguen cobrando cómputo) | `PowerState/stopped` | `resource-graph/maquinas-virtuales.json` |
| Eliminar App Service Plans sin apps | `numberOfSites = 0` | `resource-graph/app-service-plans.json` |
| Limpiar NICs, RGs vacíos, LBs sin backend | — | `nics-huerfanas`, `grupos-recursos-vacios`, `red-componentes-costosos` |
| Revisar recomendaciones Cost de Advisor | `category = Cost` | `resource-graph/advisor-recomendaciones.json` |

## 2. Cómputo
| Palanca | Detalle |
|---|---|
| **Rightsizing** | p95 de CPU diario < 40 % y memoria holgada → bajar un tamaño. Usar `metricas/utilizacion-30d.json`. |
| **Familias actuales** | Migrar series antiguas (Dv2/Dv3/Ev3, A-series) a generaciones vigentes (v5/v6), incluidas variantes AMD (`as`) o ARM/Cobalt (`ps`) si la carga es compatible: mejor precio/rendimiento. |
| **B-series (burstable)** | Para cargas con CPU promedio bajo y picos ocasionales (jump boxes, herramientas internas, dev). |
| **Apagado programado** | Dev/QA/demo: auto-shutdown o Azure Automation / Start-Stop. Un ambiente encendido 12 h × 5 días cuesta ~36 % del 24×7. |
| **Spot** | Cargas interrumpibles (batch, CI runners, node pools tolerantes): descuento de hasta 90 %. |
| **Azure Hybrid Benefit** | VMs Windows / SQL Server con licencias con SA: elimina el costo de licencia en la tarifa. `licenseType` vacío = no aplicado. |
| **Dev/Test pricing** | Suscripciones Dev/Test (EA/MCA) para no-producción: sin cargo de licencia Windows y tarifas reducidas en varios servicios. |

## 3. Compromisos (después del rightsizing)
| Palanca | Cuándo |
|---|---|
| **Azure Reservations** (1/3 años; hasta 72 %) | Carga estable en SKU y región definidos: VMs, SQL Database/MI vCore, PostgreSQL/MySQL flexible, Cosmos DB, Redis, App Service (Premium v3/Isolated v2), Storage (capacidad reservada), Log Analytics/Sentinel (commitment tiers). |
| **Savings Plan for Compute** (1/3 años; hasta 65 %) | Gasto de cómputo estable pero cambiante en SKU/región (VMs, App Service Premium v3, Functions Premium, Container Apps, AKS nodes). |
| Regla | Cubrir solo la línea base mínima (≈ p10–p20 del consumo horario), revisar utilización mensual del compromiso y usar *exchange* cuando aplique. |

## 4. PaaS y datos
| Servicio | Palancas |
|---|---|
| **App Service** | Consolidar apps en menos planes; autoscale por métricas/horario; evitar planes Premium en dev; considerar Container Apps (consumo) o Functions Flex Consumption para cargas intermitentes. |
| **Azure SQL** | Serverless (General Purpose) con auto-pause para dev/QA; elastic pools para muchas BDs pequeñas; vCore + AHB + reservas en prod; revisar retención de backups LTR. |
| **PostgreSQL / MySQL flexible** | Burstable (B-series) en no-prod, stop/start, HA solo donde el SLA lo exige, ajustar IOPS/almacenamiento. |
| **Cosmos DB** | Serverless para tráfico bajo/irregular, autoscale RU/s con máximo adecuado, revisar réplicas multirregión. |
| **Redis** | Tier adecuado; evaluar la migración hacia Azure Managed Redis según el calendario de retiro publicado por Microsoft. |
| **Storage** | Lifecycle management (Hot → Cool → Cold → Archive), revisar redundancia (GRS/RA-GRS solo donde se justifique), limpiar contenedores de diagnósticos viejos. |
| **Discos** | Premium SSD → Standard SSD en cargas sin requerimiento de IOPS; Premium SSD v2 para ajustar IOPS/throughput independientemente; dimensionar tamaño (se cobra por tier, no por uso). |

## 5. Contenedores (AKS)
Cluster autoscaler o Node Auto Provisioning, node pools Spot para cargas tolerantes, requests/limits correctos,
detener clusters de dev fuera de horario, AKS cost analysis para asignar costo por namespace, tier Free vs Standard según SLA.

## 6. Red
| Palanca | Detalle |
|---|---|
| Egress | Revisar transferencia de datos entre regiones/zonas y a internet (`costos/*/medidores`). Front Door / CDN para contenido estático. |
| Componentes fijos | VPN/ExpressRoute gateways, Azure Firewall, Application Gateway, Bastion, NAT Gateway: verificar que el SKU corresponde al uso (p. ej. Bastion Developer/Basic, App Gateway v2 con autoscale min bajo). |
| Private Endpoints | Se cobran por hora + datos: consolidar donde no aporten aislamiento real. |
| SKUs retirados | Basic Public IP y Basic Load Balancer fueron retirados el 30‑sep‑2025: migrar a Standard (riesgo operativo, no solo costo). |

## 7. Monitoreo y seguridad
| Palanca | Detalle |
|---|---|
| Log Analytics | Tablas de bajo valor a planes *Basic*/*Auxiliary*, transformaciones (DCR) para filtrar, retención interactiva vs. de largo plazo, commitment tiers si la ingesta > ~100 GB/día, daily cap en no-prod. |
| Application Insights | Sampling, quitar telemetría duplicada, workspace-based. |
| Defender for Cloud | Habilitar planes con criterio (prod sí; dev según riesgo), revisar cobertura vs. costo por recurso. |
| Diagnostic settings | Evitar enviar los mismos logs a varios destinos (Log Analytics + Storage + Event Hub/Datadog). |

## 8. Gobierno FinOps (Operate)
- Taxonomía de etiquetas obligatorias (`cliente`, `producto`, `ambiente`, `owner`, `centro-costo`) con Azure Policy
  (*require*/*inherit tag from resource group*).
- **Budgets** por suscripción/RG con alertas al 80/100/120 % y **alertas de anomalías** de Cost Management.
- **Exportaciones programadas** (formato FOCUS) a Storage + reporte (FinOps toolkit / Power BI).
- Revisión mensual: costo vs. presupuesto, utilización de compromisos, nuevas recomendaciones de Advisor.
- Azure Policy para prevenir desperdicio: SKUs permitidos en dev, regiones permitidas, bloquear IP pública Basic, etc.
