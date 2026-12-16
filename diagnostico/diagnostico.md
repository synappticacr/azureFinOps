# Diagnóstico de la infraestructura Azure — Synapptica

- **Fecha:** 2026-12-15 · **Snapshot:** [`data/snapshots/2026-12-15/`](../data/snapshots/2026-12-15/)
- **Moneda:** USD, precios de lista Pay-As-You-Go (retail). Precios oficiales consultados el 2026-12-15 en la
  Azure Retail Prices API y guardados en [`precios/`](../data/snapshots/2026-12-15/precios/).
- **Línea base de costo:** período estable **2026-11-23 → 2026-12-14** (22 días) llevado a mes (× 30.42 / 22).
  Ver [§3.1](#31-línea-base-y-calidad-de-los-datos) sobre por qué no se usan octubre ni noviembre completos.

---

## 1. Resumen ejecutivo

| Indicador | Valor |
|---|---|
| Costo actual (run-rate) | **≈ 1,807 USD/mes** (≈ 21,700 USD/año) |
| Ahorro identificado (neto, tras sumar backups faltantes) | **≈ 394 USD/mes (≈ 22 %)** → ≈ 4,730 USD/año, más ≈ 200–480 condicionados (licencias y carga real de Punto País) |
| — sin cambio de arquitectura ni compromisos (limpieza + ajuste de tamaños) | ≈ 177 USD/mes |
| — con compromiso de 1 año (Savings Plan for Compute + reserva de PostgreSQL) | ≈ 217 USD/mes adicionales |
| Cobertura de reservas / savings plans | **0 %**: todo se cobra a tarifa OnDemand |
| Recursos con etiquetas de asignación | 24 de 154 (16 %) |
| Presupuestos y alertas de costo | Ninguno en la suscripción que concentra el gasto |

**Lo más importante**

1. **El desperdicio está en el tamaño de las máquinas, no en recursos olvidados.** 8 VMs representan
   ≈ 942 USD/mes de cómputo (52 %), con CPU promedio de 0.6 % a 9 % y, en varias, menos del 20 % de la memoria en uso.
   Pero Qmatic BCR va a crecer con Punto País (enero 2027: más de 3,000 citas/día; meta de más de 8,000 tiquetes
   móviles/día en 110 sucursales) y `vm-synapptica-prod` aloja SQL Server con picos semanales. Por eso solo se
   ajustan tamaños fuera de esa ruta crítica (≈ 139 USD/mes); BCR se dimensiona con carga real en febrero.
2. **Hay riesgos que no son de costo y requieren atención inmediata:**
   - **RDP (3389) y SSH (22) abiertos a todo Internet** en 4 NSGs; Jenkins (8080) expuesto en la VM de producción.
   - **Los servidores de producción de Qmatic BCR no tienen backup**, incluida la base de datos PostgreSQL
     que corre en `vm-sql-server`.
   - **SQL Server Developer edition** en `vm-synapptica-prod`. Esa edición no está licenciada para uso en producción.
   - Las apps de `bcr-1-syn` corren sobre **.NET 8, cuyo soporte terminó el 2026-11-10**.
3. **Front Door es el 2.º rubro (≈ 257 USD/mes):** 2.6 TB/mes de salida a clientes y una tasa de caché
   estimada de apenas ~27 %. Es una oportunidad que se confirma con los logs de acceso.
4. **No hay gobierno de costos:** todo vive en una suscripción mezclando producción de clientes, QA y uso
   interno, en 5 regiones, sin etiquetas, presupuestos ni IaC. Quedaron restos de la migración desde `brazilsouth`.

---

## 2. Panorama

### 2.1 Suscripciones (todas Pay-As-You-Go, sin límite de gasto)
| Suscripción | Recursos | Costo |
|---|---|---|
| **Synapptica-Qmatic** | 152 | 100 % del gasto |
| Suscripción de Azure 1 | 2 (Network Watcher) | 0 |
| MCPP Subscription | 0 | 0 |
| Synapptica-Kontena-Synappsis | 0 | 0 |
| ISV-Synapptica-Orchestra | 0 | 0 |

### 2.2 Cargas de trabajo (run-rate mensual)
| Carga | Qué es | Región | Componentes principales | USD/mes | % |
|---|---|---|---|---|---|
| **Qmatic BCR — producción** | Gestión de filas Qmatic Orchestra para BCR | eastus2 (+ Front Door global) | `vm-orch-central` (Linux D4s_v4), `vm-sql-server` (Linux D4s_v4 con **PostgreSQL**), `vm-frontend` (Windows D2s_v3), `vm-api-gw` (Linux D2s_v3), NAT Gateway, Front Door Standard + WAF, ACS Email (`bancobcr.com`) | 913 | 50.5 % |
| **Synapptica interna** | Synappsis, Aplicantes, Kontena, API y Jenkins en una VM | westus2 | `vm-synapptica-prod` (Windows D4as_v5 + SQL Server 2022 **Developer**), Backup GRS | 358 | 19.8 % |
| **Voz en Acción BCR** | App en contenedores | eastus2 | 3 Container Apps + 2 jobs, PostgreSQL Flexible GP D2ds_v5, ACR Basic, Key Vault, 2 private endpoints | 215 | 11.9 % |
| **Orchestra QA** | Ambientes Orchestra / Ticket Mobile (incluye API para Caja de ANDE) | westus2 | `vm-orchestra` (Windows D4as_v4), `vm-ticket-mobile` (Windows D2ads_v5); **ya tienen encendido y apagado programado** con Logic Apps (≈ 8 h/día) | 172 | 9.5 % |
| **BCR SaaS (`bcr-1-syn`)** | Portal y admin (SaaS Accelerator de Marketplace) | westus2 | App Service B1 **Windows** (2 apps), SQL Database S0, Key Vault, 2 private endpoints | 85 | 4.7 % |
| **Portal Synapptica** | Sitio/portal | northcentralus | `portal-synapptica` (Linux B2as_v2) | 64 | 3.5 % |
| Citas BCR (cert) | Static Web App | westus2 | `swa-citas-cert` (Free) | 0 | — |

### 2.3 Regiones
`eastus2` (55 recursos), `westus2` (52), `brazilsouth` (21, **restos de la migración**), `northcentralus` (8), `eastus` (2).

---

## 3. Costos

### 3.1 Línea base y calidad de los datos
| Mes | Costo registrado | Comentario |
|---|---|---|
| 2026-08 | 1,229 | Qmatic BCR en `brazilsouth` |
| 2026-09 | 1,467 | Ídem |
| 2026-10 | 117 | **Solo 1–2 de octubre** |
| 2026-11 | 491 | **Solo del 23 al 30 de noviembre** |
| 2026-12 (1–14) | 816 | ≈ 58 USD/día → cierre proyectado ≈ 1,800 |

> ⚠️ **No hay registros de costo entre el 2026-10-02 y el 2026-11-22** en ninguna de las 5 suscripciones
> visibles. Coincide con la migración de Qmatic BCR de `brazilsouth` a `eastus2`. Causas posibles: la carga
> corrió en otra suscripción o tenant fuera de este alcance, hubo créditos o una suspensión, o la
> infraestructura estuvo apagada. **Pendiente de confirmar (pregunta P1).** Por eso la línea base usa
> solo el período estable posterior.

### 3.2 Distribución por servicio (run-rate)
| Servicio | USD/mes | % |
|---|---|---|
| Virtual Machines (cómputo de 8 VMs) | 942 | 52.1 % |
| Azure Front Door | 257 | 14.2 % |
| Red (IPs públicas 47, private endpoints 29, transferencia entre regiones 38, NAT 34, LB de Container Apps 18, DNS 2) | 169 | 9.4 % |
| Storage (discos administrados 147, snapshots 8) | 155 | 8.6 % |
| PostgreSQL Flexible | 144 | 8.0 % |
| App Service + SQL Database | 69 | 3.8 % |
| Backup | 37 | 2.0 % |
| Container Apps + ACR | 33 | 1.9 % |
| **Total** | **1,807** | |

Detalle por recurso y medidor: [`costos/<sub>/medidores/2026-11-23_a_2026-12-14.json`](../data/snapshots/2026-12-15/costos/2e251277-b554-41ad-a016-bd2a5ea3ec32/medidores/).

### 3.3 Cobertura de compromisos
El 100 % del costo amortizado es `OnDemand / Usage`: no hay reservas, savings plans, Azure Hybrid Benefit ni Spot.

### 3.4 Asignabilidad
Solo 24 recursos tienen etiquetas `cliente`, `app` y `env`, y 16 tienen `ambiente`, `proyecto` y `proveedor`
(dos taxonomías distintas). Hoy no es posible responder "¿cuánto cuesta el cliente BCR?" sin trabajo manual.

---

## 4. Hallazgos

Severidad: 🔴 Crítica · 🟠 Alta · 🟡 Media · ⚪ Baja. Ahorro en USD/mes a precio de lista.

### 4.1 Optimización de costos

| ID | Hallazgo | Evidencia | Ahorro est. | Sev. |
|---|---|---|---|---|
| F-01 | **`vm-sql-server` (D4s_v4, 16 GB) sobredimensionada.** Aloja PostgreSQL: CPU promedio 0.6 % (p95 5 %), usa ≈ 1.5 GB de 16 GB. Advisor coincide. | `metricas/utilizacion-30d.json`, Advisor | 0 por ahora: se mantiene por el crecimiento de Punto País (D2as_v5 ahorraría 86) | 🟡 |
| F-02 | **`vm-synapptica-prod` (D4as_v5 Windows, 260 USD/mes).** CPU promedio 9 % (p95 de los máximos 39 %, máx. 96 %), memoria p95 73 %. **Aloja la base SQL Server, con picos los martes:** no se pasa a serie B. Paga licencia Windows a tarifa D-series. | ídem, Advisor | 0 en tamaño; 134 con AHB si hay licencias (P3) | 🟡 |
| F-03 | **`vm-frontend` (D2s_v3 Windows).** CPU promedio 2.3 % con picos, ≈ 2.8 GB usados de 8. Serie Dv3 en retiro (2029-09-14). **Atenderá citas y tiquete móvil de Punto País:** el uso actual no representa la carga de 2027. | ídem | 0 por ahora; 67 con AHB (P3) | 🟡 |
| F-04 | **`vm-orch-central` (D4s_v4).** CPU promedio 3.3 % (p95 18 %), memoria p95 50 % de 16 GB. Necesita memoria, no CPU. | ídem, Advisor | 0 por ahora: Punto País (E2as_v5 ahorraría 66) | 🟡 |
| F-05 | **`vm-api-gw` (D2s_v3).** CPU p95 1 %, memoria p95 17 %. Advisor recomienda **apagarla** por inactividad, pero **el tiquete móvil y las citas pasan por ella** (confirmado por el CTO): está ociosa porque esos canales aún no tienen volumen. Con Punto País será el componente más cargado del canal móvil y hoy es una sola VM (punto único de falla). Serie Dv3 en retiro. | ídem, Advisor | 0 por ahora | 🟡 |
| F-06 | **PostgreSQL `voz-bcr-pg` en General Purpose D2ds_v5.** CPU promedio 2.5 % (máx. 57 %), memoria 19 %. | métricas | 51 (reserva de 1 año, manteniendo General Purpose). Burstable B2s ahorraría 80, pero no admite HA | 🟡 |
| F-07 | **QA Orchestra en D-series Windows.** Ya se apagan de noche, pero `vm-orchestra` es D4as_v4 (274 USD/mes si estuviera 24×7). | costos | 80 (→ B4as_v2 / B2as_v2) | 🟡 |
| F-08 | **App Service `bcr-1-syn-asp` B1 Windows** con memoria promedio 81 % (máx. 98 %). B2 Linux cuesta menos y tiene el doble de memoria. | métricas, precios | 30 y mejora el rendimiento | 🟡 |
| F-09 | **`portal-synapptica` (B2as_v2, 8 GB)** usa ≈ 1.1 GB y 0.6 % de CPU. Disco Premium P4. Única carga en `northcentralus`. | métricas | 27 (→ B2als_v2) | 🟡 |
| F-10 | **Discos de SO Premium SSD** en VMs de baja E/S (P10 ×3, P4 ×2). | inventario | 30 (→ Standard SSD) | ⚪ |
| F-11 | **Front Door: 2,599 GB/mes de salida (214 USD) + 1,901 GB/mes de transferencia intra-continente** desde `vm-orch-central` (38 USD). Eso implica ~27 % de aciertos de caché y ~300 KB por request. Probablemente contenido multimedia o estático sin caché ni compresión (pantallas, señalización). | `red-cantidades/…json` | 25–90 (se valida con logs) | 🟠 |
| F-12 | **Restos de la migración a `eastus2`:** 3 IPs públicas sin asociar en `brazilsouth` + `vnet-synapptica-IPv4`, 20 snapshots (base/final duplicados en 2 regiones), storage `stqmaticbcrsetup`, Key Vault, VNet y NSGs en Brasil. | `ips-publicas-sin-asociar`, inventario | 20 | 🟡 |
| F-13 | **Container Apps con `minReplicas: 1`** (api, web, worker). El worker no tiene regla de escalado: paga inactividad 24×7. | inventario | 15 | ⚪ |
| F-14 | **Backup de `vm-synapptica-prod` en GRS** (27 USD/mes solo de almacenamiento). | medidores | 13 (→ LRS, si no se requiere DR geográfico) | ⚪ |
| F-15 | **SQL Database S0** con 0 % de CPU (`bcr-1-synAMPSaaSDB`). | métricas | ≈ 10 (→ Basic) | ⚪ |
| F-16 | **Sin compromisos:** cómputo estable 24×7 a tarifa OnDemand. | modelo de precio | 217 (Savings Plan 1 año 166 + reserva de PostgreSQL 51) | 🟡 |

> Advisor reporta **≈ 25,000 USD/año** en reservas de VM. **No es sumable:** muestra 18 variantes por SKU
> (3 períodos de análisis × 2 plazos × alcance) e incluye SKUs de `brazilsouth` que ya no existen. El ahorro
> real por compromisos, sobre la base ya ajustada, es ≈ 217 USD/mes con 1 año (cómputo 166 + PostgreSQL 51) ([§F-16](#41-optimización-de-costos)).

### 4.2 Seguridad

| ID | Hallazgo | Evidencia | Sev. |
|---|---|---|---|
| F-20 | **RDP 3389 abierto a Internet** en `nsg-synapptica-prod` (VM de producción con SQL Server), `nsg-orchestra`, `vm-ticket-mobile-nsg`, y en `nsg-data` y `nsg-servicios` (Brasil). **SSH 22 abierto** en `portal-synapptica-nsg`. | NSGs en `inventario-recursos.json` | 🔴 |
| F-21 | **Jenkins (8080) expuesto a Internet** en la VM de producción, junto con otros puertos de aplicación (89, 90, 91, 444, 4443). En QA: Wildfly 8080, 8443, 9090 y 4000 (API Caja de ANDE), entre otros. | ídem | 🔴 |
| F-22 | **Defender for Cloud sin planes de pago.** El benchmark de seguridad de Microsoft (MCSB) marca 257 evaluaciones no conformes contra 74 conformes. No hay Secure Score registrado. | `defender-*`, `politicas-cumplimiento` | 🟠 |
| F-23 | **Apps de `bcr-1-syn` en .NET 8:** su soporte en App Service terminó el 2026-11-10. Ya no reciben parches de seguridad. | Advisor | 🟠 |
| F-24 | Storage accounts con acceso de red público (`defaultAction: Allow`), aunque sin blobs públicos y con TLS 1.2. | `storage-accounts` | 🟡 |
| F-25 | VMs sin Trusted Launch (11 recomendaciones). | Advisor | ⚪ |
| F-26 | `nsg-perimetro` (`vm-api-gw`) acepta 9090 y 3002 desde la etiqueta `AzureFrontDoor.Backend`, que cubre los Front Door de cualquier cliente de Azure. Falta validar el encabezado `X-Azure-FDID` en el origen para aceptar solo `afd-qmatic-bcr`. SSH sí está restringido a IPs conocidas. | `inventario-recursos.json` (nsg-perimetro) | 🟡 |

### 4.3 Confiabilidad

| ID | Hallazgo | Evidencia | Sev. |
|---|---|---|---|
| F-30 | **Producción de Qmatic BCR sin backup:** `vm-sql-server` (datos PostgreSQL en `disk-pg-data`), `vm-orch-central`, `vm-frontend` y `vm-api-gw`. Tampoco `portal-synapptica`. Solo `vm-synapptica-prod` tiene backup. | Advisor, `backup-y-recuperacion` | 🔴 |
| F-31 | Todo en instancia única, sin zonas de disponibilidad. Front Door con un solo origen. PostgreSQL de Voz sin HA. | Advisor (≈ 40 recs. de HA) | 🟡 (aceptable si el SLA comprometido lo permite: **pregunta P4**) |
| F-32 | **Licenciamiento:** `vm-synapptica-prod` reporta **SQL Server 2022 Developer**, que no está licenciado para producción. Riesgo de cumplimiento en una auditoría de Microsoft. | `sqlvirtualmachines` | 🟠 |
| F-33 | Retiros de servicio: Key Vault API anteriores a 2026-02-01 (retiro 2027-02-27), Dv3/Dsv3 (2029-09-14), funciones de ACS (2028-09-30). | Advisor | 🟡 |
| F-34 | Sin alertas de Service Health ni de recursos; sin VM Insights. | Advisor | 🟡 |

### 4.4 Excelencia operativa y gobierno

| ID | Hallazgo | Sev. |
|---|---|---|
| F-40 | Una sola suscripción mezcla producción de clientes, QA y uso interno, y hay 4 suscripciones vacías. Sin management groups ni separación de ambientes. | 🟡 |
| F-41 | 5 regiones para ~6 cargas pequeñas. `westus2` y `northcentralus` están más lejos de Costa Rica que `eastus2` y agregan transferencia entre regiones. | 🟡 |
| F-42 | Etiquetado mínimo (16 %) y con dos taxonomías. | 🟡 |
| F-43 | Sin presupuestos ni alertas de anomalías en `Synapptica-Qmatic`. | 🟠 |
| F-44 | Infraestructura creada a mano (snapshots `base`/`final`, nombres inconsistentes como `vm-sql-server`, que aloja PostgreSQL). Sin IaC. | 🟡 |
| F-45 | Buena práctica existente: encendido y apagado programado de QA con Logic Apps. Conviene extenderlo. | — |

---

## 5. Madurez FinOps (Crawl / Walk / Run)

| Capacidad | Actual | Objetivo 6 meses |
|---|---|---|
| Visibilidad y asignación de costos | Crawl− (sin etiquetas ni reportes) | Walk (costo por cliente y ambiente, reporte mensual) |
| Presupuestos y alertas | Ninguno | Walk (presupuesto por suscripción + anomalías) |
| Optimización de tarifa | Ninguna (0 % compromisos) | Walk (Savings Plan 1 año sobre la base) |
| Optimización de uso | Crawl (programación solo en QA) | Walk (ajuste de tamaños + revisión trimestral) |
| Gobierno | Ninguno | Crawl+ (políticas de etiquetas, regiones y SKUs permitidos) |

---

## 6. Preguntas abiertas para el CTO
| # | Pregunta | Impacta |
|---|---|---|
| P1 | ¿Qué pasó entre el 2 de octubre y el 22 de noviembre? ¿La carga corrió en otra suscripción o tenant? | Línea base, alcance |
| P2 | ~~¿`vm-api-gw` es la ruta del tiquete móvil y las citas?~~ **Sí** (CTO, 2026-12-16). Nueva: volumen actual de tiquetes y citas por día y hora pico en BCR. | F-05, Punto País |
| P3 | ¿Tienen licencias Windows Server / SQL Server con Software Assurance? ¿La base de `vm-synapptica-prod` es productiva? | F-02, F-32 |
| P4 | SLA, RTO y RPO comprometidos con BCR (Qmatic y Voz en Acción). | F-06, F-30, F-31 |
| P5 | ¿Qué contenido sirve Front Door (videos o imágenes para pantallas)? ¿Se puede activar caché y compresión? | F-11 |
| P6 | ¿La "MCPP Subscription" tiene créditos de Azure del programa de partners? | Costo neto |
| P7 | ¿El SaaS Accelerator de `bcr-1-syn` puede correr en Linux (.NET 10)? | F-08, F-23 |
