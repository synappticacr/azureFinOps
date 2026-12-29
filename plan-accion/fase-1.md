# Fase 1 — Ejecución

Aprobación del CTO: 2026-12-29 ("apliquemos la limpieza de la fase 1"). Reglas de ADR-0005.
Inventario de solo lectura hecho antes de cada cambio (2026-12-29, 23:00 UTC).

## Hallazgos del inventario que cambian el plan

| Recurso | Hallazgo | Decisión |
|---|---|---|
| `pip-api-gw`, `pip-frontend`, `pip-orch-afd` (Brasil) | Siguen siendo **orígenes de Front Door** con prioridad 2 en `og-apigw`, `og-webbooking`, `og-orchestra` y `og-orchestra-ws`. Sin IP asociada no funcionan. | **No borrar todavía.** Si Azure reasigna esas IPs a otro cliente, un failover enviaría tráfico de BCR a un servidor ajeno. Primero quitar esos 4 orígenes (requiere aprobación: cambio en Front Door de producción). |
| `kv-qmatic-bcr` (Brasil) | Front Door tiene registrado el secreto `bcr-tls-bancobcr` de ese Key Vault (ningún dominio lo usa; los dominios usan `kv-qmatic-bcr-eus2`). Protección de purga activa. | Conservar. Costo ≈ 0. |
| `stqmaticbcrsetup` | 6 MB en el contenedor `installers`. | Conservar hasta confirmar si los instaladores se necesitan. Ahorro ≈ 0. |
| `voz-bcr-worker` | Sin ingress ni regla de escalado. Con `minReplicas: 0` no volvería a arrancar. | A-11 en espera: hace falta saber qué procesa el worker (cola, cron o base de datos) para definir la regla KEDA. |
| Vault `vm-synapptica-prod` | GRS, 653 GB. | A-12 en espera de decisión: pasar a LRS implica vault nuevo, conservar el viejo ≈ 30 días (costo doble ese mes) y perder la copia en otra región del backup del SQL Server de producción. |
| `bcr-1-synAMPSaaSDB` | 30 MB, 0 % DTU, restauración (PITR) de 7 días, sin LTR. | Basic es seguro: no pierde retención. |

## Registro de ejecución

| Fecha (UTC) | Acción | Cambio | Resultado |
|---|---|---|---|
| 2026-12-29 23:10 | A-14 | Workspace temporal `law-finops-afd` (`rg-monitoreo`, eastus2, tope 1 GB/día, retención 30 días) y diagnóstico `finops-a14-accesslog` de `afd-qmatic-bcr` (solo `FrontDoorAccessLog`, tabla dedicada) | ✅ |

**Costo de A-14:** ≈ 260 mil solicitudes/día → ≈ 0.5 GB/día a 2.76 USD/GB ≈ 10 USD por 7 días (máximo ≈ 19 por el tope).
**Retiro:** 2027-01-06: analizar top de URLs por bytes, borrar el diagnóstico y el workspace.

## Pendiente

- A-10, borrados aprobados (en espera de permiso de ejecución): 10 snapshots de Brasil, 5 snapshots `*-base` de
  eastus2, `vnet-qmatic-bcr` y sus 4 NSGs, IP `vnet-synapptica-IPv4`. Los `*-final` de eastus2 se conservan hasta
  la prueba de restauración.
- A-13: `bcr-1-synAMPSaaSDB` de S0 a Basic (2 GB) (en espera de permiso de ejecución).
- Quitar los orígenes de Brasil en Front Door y luego borrar las 3 IPs.
- A-11 y A-12: decisiones arriba.
