# Fase 1 — Ejecución

Aprobación del CTO: 2026-12-29 ("apliquemos la limpieza de la fase 1"). Reglas de ADR-0005.
Inventario de solo lectura hecho antes de cada cambio (2026-12-29, 23:00 UTC).

## Hallazgos del inventario que cambian el plan

| Recurso | Hallazgo | Decisión |
|---|---|---|
| `pip-api-gw`, `pip-frontend`, `pip-orch-afd` (Brasil) | Siguen siendo **orígenes de Front Door** con prioridad 2 en `og-apigw`, `og-webbooking`, `og-orchestra` y `og-orchestra-ws`. Sin IP asociada no funcionan. | Si Azure reasigna esas IPs a otro cliente, un failover enviaría tráfico de BCR a un servidor ajeno. Por eso primero se quitaron los 4 orígenes (aprobado por el CTO) y después se borraron las IPs. |
| `kv-qmatic-bcr` (Brasil) | Front Door tiene registrado el secreto `bcr-tls-bancobcr` de ese Key Vault (ningún dominio lo usa; los dominios usan `kv-qmatic-bcr-eus2`). Protección de purga activa. | Conservar. Costo ≈ 0. |
| `stqmaticbcrsetup` | 6 MB en el contenedor `installers`. | Conservar hasta confirmar si los instaladores se necesitan. Ahorro ≈ 0. |
| `voz-bcr-worker` | Sin ingress ni regla de escalado. Con `minReplicas: 0` no volvería a arrancar. | A-11 en espera: hace falta saber qué procesa el worker (cola, cron o base de datos) para definir la regla KEDA. |
| Vault `vm-synapptica-prod` | GRS, 653 GB. | A-12 en espera de decisión: pasar a LRS implica vault nuevo, conservar el viejo ≈ 30 días (costo doble ese mes) y perder la copia en otra región del backup del SQL Server de producción. |
| `bcr-1-synAMPSaaSDB` | 30 MB, 0 % DTU, restauración (PITR) de 7 días, sin LTR. | Basic es seguro: no pierde retención. |

## Registro de ejecución

| Fecha (UTC) | Acción | Cambio | Resultado |
|---|---|---|---|
| 2026-12-29 23:10 | A-14 | Workspace temporal `law-finops-afd` (`rg-monitoreo`, eastus2, tope 1 GB/día, retención 30 días) y diagnóstico `finops-a14-accesslog` de `afd-qmatic-bcr` (solo `FrontDoorAccessLog`, tabla dedicada) | ✅ |
| 2026-12-29 23:20 | A-10 | Borrados 15 snapshots: los 10 de `brazilsouth` y los 5 `*-base` de `eastus2` | ✅ |
| 2026-12-29 23:20 | A-10 | Borrados `vnet-qmatic-bcr` y los NSGs `nsg-app`, `nsg-data`, `nsg-perimetro`, `nsg-servicios` (Brasil) | ✅ |
| 2026-12-29 23:20 | A-10 | Borrada la IP sin asociar `vnet-synapptica-IPv4` (westus2) | ✅ |
| 2026-12-29 23:20 | A-13 | `bcr-1-synAMPSaaSDB` de S0 a Basic (5 DTU, 2 GB). Estado Online | ✅ |
| 2026-12-29 23:23 | A-10 | Front Door: quitados los orígenes de respaldo en Brasil `origin-orch-central`, `origin-orch-ws`, `origin-apigw` y `origin-webbooking` (salud 0 %). Antes se confirmó salud 100 % de los orígenes de eastus2 | ✅ |
| 2026-12-29 23:25 | A-10 | Borradas las IPs `pip-api-gw`, `pip-frontend` y `pip-orch-afd` (Brasil), ya sin referencias en Front Door | ✅ |
| 2026-12-29 23:33 | A-10 | Verificación: tráfico de Front Door estable y 5xx ≈ 1 %, igual que antes del cambio | ✅ |

**Costo de A-14:** ≈ 260 mil solicitudes/día → ≈ 0.5 GB/día a 2.76 USD/GB ≈ 10 USD por 7 días (máximo ≈ 19 por el tope).
**Retiro:** 2027-01-06: analizar top de URLs por bytes, borrar el diagnóstico y el workspace.

**Quedan en Brasil (a propósito):** `kv-qmatic-bcr` y `stqmaticbcrsetup`. Ahorro aplicado hoy ≈ 31 USD/mes
(snapshots, 4 IPs y SQL); se confirma en la factura de enero.

**Nota:** cada grupo de orígenes de Front Door (`og-orchestra`, `og-orchestra-ws`, `og-apigw`, `og-webbooking`)
quedó con un solo origen, en eastus2. Antes tampoco había respaldo real: los de Brasil no respondían.

## Pendiente

- Snapshots `*-final` de eastus2: borrar después de la prueba de restauración de `vm-sql-server`.
- A-11 y A-12: decisiones arriba.
