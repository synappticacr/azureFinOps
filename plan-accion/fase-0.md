# Fase 0 — Riesgos críticos y gobierno (semanas 1–2)

- **Objetivo:** cerrar las exposiciones de seguridad, garantizar que la producción se pueda recuperar y
  poner las bases de control de costos **antes** de tocar tamaños.
- **Costo:** ≈ +54 USD/mes esperado (rango 40–91) por los backups de A-02. Todo lo demás es configuración sin costo.
- **Quién ejecuta:** el equipo de Synapptica desde Cloud Shell/portal, o Claude con un token nuevo y
  **aprobación explícita por acción** (regla 1 de `CLAUDE.md`).
- Precios: Azure Retail Prices API, 2026-12-16 (backup: 2026-12-22).

## Insumos que necesito del CTO antes de empezar

| # | Insumo | Para |
|---|---|---|
| I-1 | IPs públicas fijas desde donde se administra: oficina, casas del equipo, VPN | A-01 |
| I-2 | Qué puertos de aplicación **deben** ser públicos y para quién (p. ej., ¿BCR o Caja de ANDE consumen 4000, 8080 o 9090 en QA?) | A-01 |
| I-3 | Correo(s) o grupo para alertas de costo y salud del servicio | A-03 |
| I-4 | Dueño de cada carga (para la etiqueta `owner`) | A-04 |
| I-5 | ¿La base SQL de `vm-synapptica-prod` tiene datos productivos? ¿Cuánto pesa? | A-05 |
| I-6 | Ventana permitida para cambios en producción de BCR | A-02, fase 2 |

**Respuestas del CTO (2026-12-29):**
- **I-1:** no hay IPs fijas; se administra desde las casas del equipo, con IP variable. Restringir por IP no
  sirve: A-01a cambia de diseño (ver abajo).
- **I-3:** alertas a `soporte@synapptica.net` y al correo del CTO.
- **I-6:** ventana para reiniciar PostgreSQL de BCR: **20:00 hora de Costa Rica** (02:00 UTC).
- El CTO aprobó iniciar la fase 0.

## Calendario

| Día | Acción |
|---|---|
| 1 | A-01a: cerrar RDP, SSH y Jenkins a Internet (bajo riesgo: solo afecta a administradores) |
| 1–2 | A-02: vaults y backup de producción; primer respaldo manual |
| 2 | A-03: presupuesto, alertas de anomalías y de Service Health |
| 3–5 | A-01b: restringir puertos de aplicación según I-2 |
| 5–8 | A-04: etiquetas y política de herencia |
| 8–10 | A-05: decisión sobre la licencia SQL; A-06: plan de migración a .NET 10 |
| 10 | **Prueba de restauración** de `vm-sql-server` en una red aislada (cierra A-02) |

---

## A-01 · Cerrar accesos expuestos a Internet 🔴

**Situación:** reglas `Allow` con origen `*` o `Internet` (evidencia en `resource-graph/inventario-recursos.json`):

| NSG (RG) | Reglas abiertas a Internet | Carga |
|---|---|---|
| `nsg-synapptica-prod` (rg-synapptica-prod) | **RDP 3389**, **Jenkins 8080**, 80, 443, 89, 90, 91, 444, 4443 | Interna, producción |
| `nsg-orchestra` (rg-orchestra) | **RDP 3389**, 8080 (Wildfly), 8443, 3001, 3002, 8787, 8888, 4445, 8086, 8446, 443, 4000 (API Caja de ANDE), 8445, 9090 | QA |
| `vm-ticket-mobile-nsg` (orchestra) | **RDP 3389**, 81, 4445, 8080, 9090, 9091 | QA |
| `portal-synapptica-nsg` (portal-synapptica) | **SSH 22**, 80, 443 | Portal |
| `nsg-data`, `nsg-servicios`, `nsg-app` (rg-qmatic-bcr-prod, Brasil) | RDP 3389 (×2), 8888/8989 | Restos de la migración |

Los NSGs de producción de Qmatic BCR en `eastus2` **no** tienen reglas abiertas a todo Internet.

**A-01a — Administración (día 1)**
1. En cada regla RDP/SSH, cambiar el origen `*` por las IPs de I-1.
   ```bash
   az network nsg rule update -g rg-synapptica-prod --nsg-name nsg-synapptica-prod -n default-allow-rdp --source-address-prefixes <IP_OFICINA>/32 <IP_VPN>/32
   ```
   Repetir para `nsg-orchestra/default-allow-rdp`, `vm-ticket-mobile-nsg/RDP` y `portal-synapptica-nsg/SSH`.
2. Jenkins (8080) en producción: restringir igual a I-1. Se elimina la regla cuando Jenkins salga de la VM (fase 2).
3. NSGs de Brasil: verificar que no estén asociados a ninguna subred o NIC y eliminarlos (es parte de A-10).
   ```bash
   az network nsg show -g rg-qmatic-bcr-prod -n nsg-data --query "{subnets:subnets[].id, nics:networkInterfaces[].id}"
   ```

**Rediseño por IP variable (2026-12-29).** Sin IPs fijas, la regla no se puede limitar a un origen. Opciones
(precios de lista, Retail Prices API, 29 dic 2026):

| Opción | Costo USD/mes | Cubre Jenkins 8080 | Comentario |
|---|---|---|---|
| **JIT** (Defender for Servers Plan 2) | 14.60 por VM encendida (0.02 USD/h). A nivel de suscripción ≈ 97 (6 VMs 24×7 + QA 8 h/día) | Sí | El puerto queda cerrado; el admin pide acceso en el portal y se abre solo para **su IP del momento** por 1–3 h, con auditoría. Incluye EDR y análisis de vulnerabilidades (cubre F-22) |
| **Azure Bastion Developer** | 0 | No (solo RDP/SSH desde el portal) | Una sesión a la vez y disponible solo en algunas regiones: verificar eastus2, westus2 y northcentralus antes de elegirla |
| Azure Bastion Basic | ≈ 139 por VNet (0.19 USD/h) | No | Hay 3–4 VNets en 3 regiones: ≈ 420–560/mes. Desproporcionado |
| VPN punto a sitio (VPN Gateway Basic) | ≈ 26 por gateway + 0.01 USD/h por conexión | Sí | Certificados por usuario; un gateway por región o peering global. Más operación |
| Cerrar y usar Run Command / Serial Console | 0 | No | Solo para emergencias; no sirve para trabajo diario |

**Recomendación:** cerrar RDP, SSH y Jenkins a Internet el día 1 y habilitar **JIT** en las VMs que se
administran a diario (`vm-synapptica-prod`, `portal-synapptica` y QA). Las VMs de BCR ya limitan SSH a IPs
conocidas y a la red interna. Si el costo de JIT no se justifica, Bastion Developer cubre RDP/SSH sin costo
(si está disponible en la región), y Jenkins se accede por un túnel SSH hasta que salga de la VM (fase 2).

**Alternativas de acceso administrativo, sin abrir puertos (análisis original):**

| Opción | Costo | Comentario |
|---|---|---|
| Restringir por IP de origen (recomendado ahora) | 0 | Inmediato; requiere IPs fijas |
| Azure Bastion **Developer** | 0 | Verificar disponibilidad en `westus2`, `eastus2` y `northcentralus`; una sesión a la vez, desde el portal |
| Azure Bastion Basic | ≈ 140 USD/mes por VNet | Desproporcionado para este tamaño de infraestructura |
| Just-in-time (Defender for Servers P2) | ≈ 15 USD/VM/mes | Abre el puerto solo bajo pedido y con auditoría |

**A-01b — Puertos de aplicación (días 3–5).** Con I-2, dejar abiertos solo los puertos que deben ser
públicos. Restringir el resto a las IPs de los consumidores (BCR, Caja de ANDE) o cerrarlos. En QA, nada
debería estar abierto a todo Internet. Los puertos HTTP sin TLS (80, 81, 89, 90, 91, 8080, 8086) se deben
pasar a HTTPS o poner detrás de Front Door.

- **Validación:** desde una IP fuera de la lista, `Test-NetConnection <ip> -Port 3389` debe fallar; desde la oficina, conectar.
- **Rollback:** volver a poner el origen anterior en la regla (segundos).
- **Riesgo:** bajo para RDP, SSH y Jenkins; medio para los puertos de aplicación, porque puede haber
  integraciones no documentadas. Por eso esos van después y con I-2.

## A-02 · Backup de producción 🔴

**Situación:** de las cargas de producción, solo `vm-synapptica-prod` tiene backup (vault GRS en westus2).
Qmatic BCR no tiene **ningún** respaldo: si se borra o corrompe `vm-sql-server`, se pierden las citas, los
tiquetes y la configuración de Orchestra de BCR. `portal-synapptica` tampoco tiene.
Evidencia: `resource-graph/backup-y-recuperacion.json`, Advisor.

### Qué se protege

| VM | Rol | Discos (aprovisionado) | Qué se pierde hoy si falla |
|---|---|---|---|
| `vm-sql-server` | PostgreSQL de BCR | SO 128 GB + `disk-pg-data` 64 GB, Premium | **Datos**: citas, tiquetes, configuración |
| `vm-orch-central` | Orchestra central | SO 128 GB | Instalación y configuración de Orchestra |
| `vm-api-gw` | API Gateway + tiquete móvil (Front Door → 9090, 3002) | SO 30 GB | Canal móvil y citas |
| `vm-frontend` | Frontend Windows | SO 127 GB | Frontend de citas |
| `portal-synapptica` | Portal (northcentralus) | SO 30 GB | Portal |

### Diseño: dos capas

| Capa | Para qué | Cómo | RPO (pérdida máx.) | RTO (tiempo de vuelta) |
|---|---|---|---|---|
| **1. Backup de VM** (Azure Backup) | Perder o dañar un servidor completo | Snapshot diario + copia en el vault | 24 h | ≈ 30–60 min desde el snapshot (últimos 2 días); horas desde el vault |
| **2. Backup de la base de datos** (PostgreSQL) | Error humano, borrado o corrupción de datos | **2a:** `pg_dump` diario. **2b:** archivado continuo de WAL con pgBackRest o WAL-G (restauración a un punto en el tiempo) | 2a: 24 h · 2b: **≈ 5 min** | 30–60 min (según tamaño) |

La capa 1 sola no basta para BCR: el snapshot de VM es consistente a nivel de sistema de archivos, no de
transacción, y con un respaldo diario se podría perder un día de citas. Con Punto País (más de 3,000 citas/día)
la capa **2b** debe estar lista **antes del lanzamiento**.

### Pasos

**Día 1 — Vault y política (sin impacto en el servicio)**
1. Verificar que el agente de VM esté activo en las 4 VMs y que la salida a Azure esté permitida (NAT Gateway
   existente; si se restringe la salida, abrir las etiquetas `AzureBackup`, `Storage` y `AzureActiveDirectory`).
   ```bash
   for vm in vm-sql-server vm-orch-central vm-frontend vm-api-gw; do az vm get-instance-view -g rg-qmatic-bcr-eus2 -n $vm --query "{vm:name, agente:instanceView.vmAgent.statuses[0].displayStatus}" -o tsv; done
   ```
2. Crear el vault `rsv-prod-eus2` en eastus2 y fijar **LRS antes de proteger la primera VM** (después no se puede cambiar).
   ```bash
   az backup vault create -g rg-qmatic-bcr-eus2 -n rsv-prod-eus2 -l eastus2
   ```
   ```bash
   az backup vault backup-properties set -g rg-qmatic-bcr-eus2 -n rsv-prod-eus2 --backup-storage-redundancy LocallyRedundant --soft-delete-feature-state Enable
   ```
3. Seguridad del vault: soft delete activo (14 días, sin costo) e **inmutabilidad** en modo desbloqueado, para que
   nadie (ni un atacante con credenciales) pueda borrar los puntos de recuperación antes de tiempo.
4. Política `pol-diaria-bcr` (Standard): diaria a las **02:00 hora de Costa Rica** (08:00 UTC), restauración
   instantánea de 2 días, retención de **30 diarias + 8 semanales** (domingo). Opcional: 12 mensuales si BCR o
   el regulador exigen retención anual (P4).
5. Proteger las 4 VMs y lanzar el **primer backup a demanda** para no esperar a la noche.
   ```bash
   for vm in vm-sql-server vm-orch-central vm-frontend vm-api-gw; do az backup protection enable-for-vm -g rg-qmatic-bcr-eus2 --vault-name rsv-prod-eus2 --vm $vm --policy-name pol-diaria-bcr; done
   ```
6. Portal: vault `rsv-portal-ncus` en northcentralus con la misma política (el vault debe estar en la región de la VM).
7. Alertas: alertas de Azure Monitor para trabajos de backup fallidos, enviadas al grupo de I-3.

**Día 2 — Capa 2a: `pg_dump` diario**
8. En `stqmaticbcreus2`: contenedor privado `pg-backups`, regla de ciclo de vida que borra a los 30 días, soft
   delete de blobs, y firewall de la cuenta limitado a la subred de `vm-sql-server` (hoy la cuenta tiene red
   pública abierta, F-24).
9. Identidad administrada en `vm-sql-server` con rol *Storage Blob Data Contributor* solo sobre ese contenedor
   (sin llaves ni SAS guardados en la VM).
10. `cron` a las 01:30: `pg_dump -Fc` de cada base y subida con `azcopy --identity`. Verificar el tamaño y la
    duración del primer dump.

**Antes de Punto País — Capa 2b: restauración a un punto en el tiempo**
11. pgBackRest o WAL-G con repositorio en blob: respaldo completo semanal, diferencial diario y archivado
    continuo de WAL (retención de 14 días).
12. Requiere cambiar `archive_mode = on` en PostgreSQL, y **ese cambio exige reiniciar PostgreSQL**: hacerlo en
    la ventana de mantenimiento de I-6 (≈ 5 min de corte).

**Día 10 — Prueba de restauración (cierra A-02)**
13. Restaurar `vm-sql-server` desde un punto de recuperación como VM nueva, en una VNet aislada (sin peering ni
    IP pública). Verificar que PostgreSQL levanta y que los conteos de citas y tiquetes coinciden.
14. Restaurar el último `pg_dump` en esa VM y medir el tiempo. Documentar el RTO real en un runbook.
15. Borrar los recursos de la prueba.

### Costos (precio de lista, Retail Prices API, 22 dic 2026)

**Precios unitarios**

| Concepto | Precio |
|---|---|
| Instancia protegida de VM ≤ 50 GB de datos usados | 5 USD/mes |
| Instancia protegida de VM de 50 a 500 GB | 10 USD/mes |
| Almacenamiento del vault LRS | 0.0224 USD/GB-mes (GRS: 0.0448 · ZRS: 0.028) |
| Snapshots de restauración instantánea (incrementales) | 0.05 USD/GB-mes |
| Blob Hot LRS (WAL) / Cool LRS (dumps) | 0.0184 / 0.01 USD/GB-mes |

Azure Backup cobra por los **datos usados**, no por el disco aprovisionado. Esos datos no se pueden leer desde
la API de Azure, así que se usa un rango: 50 % de lo aprovisionado (esperado) y 100 % (peor caso).

| Concepto | Esperado (≈ 255 GB usados) | Peor caso (507 GB) |
|---|---|---|
| Instancias protegidas: 3 × 10 + 2 × 5 | 40 | 40 |
| Vault LRS (30 diarias + 8 semanales ≈ 1.5–2 × los datos) | 9 | 23 |
| Snapshots de restauración instantánea (2 días) | 3 | 25 |
| Blob para `pg_dump` y WAL | 2 | 3 |
| **Total mensual** | **≈ 54** | **≈ 91** |
| **Total anual** | **≈ 650** | **≈ 1,090** |

- Si alguna VM usa menos de 50 GB, su instancia baja a 5 USD (mínimo: 25 USD en instancias protegidas).
- Prueba de restauración: ≈ 2 USD por prueba (VM y discos temporales durante unas horas).
- **Opciones:** GRS en vez de LRS (+4 a +23 USD/mes, permite restaurar en otra región); retención de 12
  mensuales (+2 a +10 USD/mes).
- **El costo real se ve a las 48 h:** el vault muestra el tamaño de cada instancia protegida y el almacenamiento usado.

**Validación:** primer backup completo de las 5 VMs, `pg_dump` del día en el contenedor, alerta de prueba
recibida y restauración de `vm-sql-server` exitosa.
**Riesgo para el servicio:** nulo en las capas 1 y 2a (el snapshot no detiene la VM; el respaldo corre a las
02:00). La capa 2b requiere un reinicio de PostgreSQL de ≈ 5 min en ventana.
**Permisos para ejecutar:** *Backup Contributor* y *Virtual Machine Contributor* sobre `rg-qmatic-bcr-eus2` y
`portal-synapptica`, y *Storage Account Contributor* sobre `stqmaticbcreus2`. El token actual de esta sesión es
de solo lectura: lo ejecuta el equipo desde Cloud Shell, o Claude con un token con esos roles y tu aprobación.

## A-03 · Presupuesto y alertas 🟠

| Elemento | Configuración | Dónde |
|---|---|---|
| Grupo de acciones | `ag-finops` con los correos de I-3 | Monitor → Alerts → Action groups |
| Presupuesto | `Synapptica-Qmatic`, 2,000 USD/mes; alertas al 80 % y 100 % del real y al 120 % del pronóstico | Cost Management → Budgets |
| Anomalías | Alerta de anomalías diaria en la suscripción | Cost Management → Cost alerts → Anomaly alert |
| Service Health | Incidentes, mantenimientos y avisos de seguridad en eastus2, westus2, northcentralus y Global | Service Health → Health alerts |
| Resource Health | VMs de producción (no disponibles / degradadas) | Monitor → Alerts |

Costo 0 (las alertas de registro de actividad no se cobran). Al bajar el run-rate en la fase 2, el
presupuesto se ajusta a ≈ 1,300 USD/mes.

## A-04 · Etiquetas y política 🟡

**Taxonomía** (sustituye a las dos actuales: `env`/`cliente`/`app` y `ambiente`/`proyecto`/`proveedor`):

| Etiqueta | Valores |
|---|---|
| `cliente` | `bcr`, `caja-ande`, `synapptica` |
| `producto` | `qmatic-orchestra`, `voz-en-accion`, `saas-accelerator`, `synappsis`, `kontena`, `portal`, `citas` |
| `ambiente` | `prod`, `qa`, `cert`, `dev` |
| `owner` | correo del responsable (I-4) |
| `centro-costo` | según contabilidad |

**Pasos:** etiquetar los 13 RGs con recursos; asignar 5 veces la política integrada *Inherit a tag from the
resource group if missing* (una por etiqueta) con tarea de remediación; asignar *Require a tag on resource
groups* para `cliente`, `ambiente` y `owner`, para que los RGs nuevos nazcan etiquetados. Resultado: costo por
cliente y ambiente en Cost Analysis en ~48 h.

## A-05 · Licencia de SQL Server en `vm-synapptica-prod` 🟠

La extensión SQL IaaS reporta **SQL Server 2022 Developer**, licenciado solo para desarrollo y pruebas. Si la
VM atiende producción (Synappsis, Kontena, Aplicantes), hay un incumplimiento de licencia.

1. Confirmar en la VM: `SELECT SERVERPROPERTY('Edition'), SERVERPROPERTY('ProductVersion');` y el tamaño de cada base.
2. Elegir según I-5:

| Opción | Costo de licencia | Cuándo |
|---|---|---|
| **SQL Server Express** | 0 | Cada base ≤ 10 GB; usa como máximo 4 núcleos y ≈ 1.4 GB de buffer pool |
| **Azure SQL Database** (por base) | Desde ≈ 5 USD/mes (Basic) o serverless | Bases chicas; además saca la base de la VM y simplifica el backup |
| SQL Server Standard pago por uso en la VM | **292 USD/mes** (1–4 vCPU) | Solo si se necesitan funciones de Standard y no hay licencia propia |
| Licencia propia con Software Assurance (AHB) | 0 adicional | Si existe (P3) |

3. Documentar la decisión en un ADR.

## A-06 · Plan de salida de .NET 8 🟠

`bcr-1-syn-admin` y `bcr-1-syn-portal` usan .NET 8 en App Service, **sin soporte desde el 2026-11-10**.
1. Actualizar `TargetFramework` a `net10.0` y los paquetes; compilar y probar localmente.
2. Crear el plan **B2 Linux** (A-28), desplegar ahí, probar y cambiar el DNS o el dominio personalizado.
3. Eliminar el plan B1 Windows.

En la fase 0 queda el plan y la estimación. La ejecución se hace con A-28 (fase 2).

---

## Registro de ejecución

Ejecutado por Claude desde la sesión cloud con token de ARM del CTO (ADR-0005). Hora en UTC.

| Fecha y hora | Acción | Recurso creado | Resultado |
|---|---|---|---|
| 2026-12-29 21:50 | A-03 | Grupo de recursos `rg-monitoreo` (eastus2) | ✅ |
| 2026-12-29 21:50 | A-03 | Grupo de acciones `ag-finops`: `soporte@` y correo del CTO | ✅ (Azure envía un correo de confirmación a cada destinatario) |
| 2026-12-29 21:50 | A-03 | Alerta `alerta-service-health`: incidentes, mantenimientos, seguridad y acción requerida en East US 2, West US 2, North Central US y Global | ✅ |
| 2026-12-29 21:50 | A-03 | Alerta `alerta-resource-health-vms-prod`: VMs no disponibles o degradadas en `rg-qmatic-bcr-eus2`, `rg-synapptica-prod` y `portal-synapptica` | ✅ |
| 2026-12-29 21:50 | A-03 | Presupuesto `presupuesto-synapptica-qmatic`: 2,000 USD/mes, avisos al 80 % y 100 % real y 120 % pronosticado | ✅ |
| 2026-12-29 21:50 | A-03 | Alerta de anomalías de costo diaria `anomalias-diarias` | ✅ |
| 2026-12-29 21:52 | A-02 | Vault `rsv-prod-eus2` (eastus2): LRS, inmutabilidad desbloqueada, soft delete 14 días | ✅ |
| 2026-12-29 21:53 | A-02 | Vault `rsv-portal-ncus` (northcentralus): misma configuración | ✅ |
| 2026-12-29 21:54 | A-02 | Política `pol-diaria-bcr` en ambos vaults: 02:00 hora de Costa Rica, restauración instantánea 2 días, 30 diarias + 8 semanales | ✅ |
| 2026-12-29 21:55–22:05 | A-02 | Protección y primer backup a demanda de `vm-sql-server`, `vm-orch-central`, `vm-frontend`, `vm-api-gw` y `portal-synapptica` | ✅ protegidas; primer backup completo en curso |

| 2026-12-29 22:31 | A-02 2a | Contenedor privado `pg-backups` en `stqmaticbcreus2` y regla de ciclo de vida `borrar-pg-backups-30d` (solo ese contenedor) | ✅ |
| 2026-12-29 22:43 | A-02 2a | Inspección de solo lectura de `vm-sql-server`: Ubuntu 22.04, PostgreSQL 15.18, datos en `/data/postgresql`, 10 bases que suman ≈ 1.3 GB (`qmatic_local` 879 MB, `statdb` 263 MB), `archive_mode = off`, `wal_level = replica`, sin respaldos programados | ✅ |
| 2026-12-29 22:44 | A-02 2a | Identidad administrada en `vm-sql-server` con rol *Storage Blob Data Contributor* solo sobre `pg-backups` | ✅ |
| 2026-12-29 22:44 | A-02 2a | azcopy 10.34.4, script `/usr/local/bin/pg-backup.sh` y `/etc/cron.d/pg-backup` a las 07:30 UTC (01:30 Costa Rica). Log en `/var/log/pg-backup.log` | ✅ |
| 2026-12-29 22:45 | A-02 2a | **Prueba completa:** 10 bases + roles, 151 MB comprimidos, 28 s, subidos a `pg-backups/dumps/20261229T224433Z/` | ✅ |
| 2026-12-29 22:48 | A-02 1 | Primer backup completo de `vm-sql-server` en el vault (snapshot, transferencia y validación) | ✅ |

| 2026-12-29 23:10 | A-02 2a | Rol *Monitoring Metrics Publisher* (solo sobre `vm-sql-server`) y alerta `alerta-pg-dump-fallo` (severidad 1, a `ag-finops`) si la métrica `pgbackup/fallo` > 0 | ✅ |
| 2026-12-29 23:12 | A-02 2a | `pg-backup.sh` v2: publica `pgbackup/fallo` (0/1) y `pgbackup/tamano_mb`. Prueba: `fallo = 0`, 145 MB, visible en Azure Monitor | ✅ |

| 2026-12-30 00:5x | A-02 2a | Regla de borrado a 30 días limitada a `pg-backups/dumps/` (antes cubría todo el contenedor y habría dañado el repositorio de pgBackRest) | ✅ |
| 2026-12-30 00:5x | A-02 2b | pgBackRest 2.60.2 en `vm-sql-server` con identidad administrada; stanza `bcr` creada en `pg-backups/pgbackrest/`. Retención 14 días, zstd, `archive-push-queue-max` 8 GiB. PostgreSQL sin reiniciar | ✅ |
| 2026-12-30 00:5x | A-02 2b | `/usr/local/bin/pg-wal.sh` y `/etc/cron.d/pg-wal` (full domingo, diff diario a las 06:30 UTC, verificación cada 15 min) y alerta `alerta-pg-wal-fallo` | ✅ |
| 2026-12-30 00:5x | A-02 1 | Primer backup completo de `vm-orch-central`, `vm-frontend` y `vm-api-gw`; `portal-synapptica` en curso | ✅ |

| 2026-12-30 02:00 | A-02 2b | Activación de WAL **no ejecutada**: el token de Azure había vencido y no se cargó uno nuevo. PostgreSQL sin reiniciar, `archive_mode = off` | ⏸️ reprogramar |

| 2026-12-30 14:20 | A-03 | Grupo `ag-vm-synapptica-prod` (rquesada, gespinoza y correo del CTO) y 4 alertas solo de `vm-synapptica-prod`: Resource Health, disponibilidad < 1 (5 min), CPU > 90 % (15 min), memoria libre < 1 GB (15 min). Umbral de memoria fijado con 30 días de historial (con 1.5 GB habría 77 muestras en alarma; con 1 GB, 3). El espacio en disco no queda cubierto (requiere Azure Monitor Agent) | ✅ |

| 2026-12-30 14:4x | A-02 2b | Activación de WAL programada en la VM (`systemd` `pg-wal-activacion`, 2026-12-31 02:00 UTC = 30/12 20:00 Costa Rica). Revierte si PostgreSQL no levanta; publica `pgbackup/wal_fallo` si algo falla o Orchestra no se reconecta. Cancelar antes: `systemctl stop pg-wal-activacion.timer` | ⏳ verificar |

| 2026-12-30 16:00 | A-03 | Disco de `vm-synapptica-prod` (vía clásica): `law-vm-synapptica`, Azure Monitor Agent 1.47, `dcr-vm-synapptica-discos` (espacio libre por unidad cada 5 min) y alertas `…-disco-15` y `…-disco-5` hacia `ag-vm-synapptica-prod`. ≈ 2 USD/mes | ✅ |
| 2026-12-30 16:03 | Hallazgo | **`D:` (disco de datos, 128 GB Premium P10) con 6.3 % libre (≈ 8 GB)**; `C:` con 31.8 %. Ampliar a P15 (256 GB): 34.56 vs 17.92 USD/mes (+16.64/mes, +199.68/año, lista West US 2). Se puede ampliar sin detener la VM; no se puede reducir después | ⚠️ decidir |

| 2026-12-30 | Decisión CTO | La revisión del espacio de `D:` en `vm-synapptica-prod` se hace con el equipo en **enero 2027**. Mientras tanto la vigilan las alertas de disco; el historial queda en `law-vm-synapptica` | ⏳ enero |

| 2026-12-30 16:4x | A-42 | Grupo `ag-bcr-capacidad` (soporte, jporras y correo del CTO) y 7 alertas: VMs de BCR (disponibilidad, CPU > 70 %, memoria > 85 % de uso en 16 GB y 8 GB) y Front Door (5xx > 10 %, latencia de origen > 3 s, salud de origen < 50 %). ≈ 1.50 USD/mes | ✅ |
| 2026-12-30 16:4x | A-03 | Presupuesto `presupuesto-synapptica-qmatic`: destinatarios solo jporras y correo del CTO (se quitan soporte y el grupo `ag-finops`). Umbrales y monto sin cambios. La alerta de anomalías no se modificó | ✅ |
| 2026-12-30 16:4x | Hallazgo | Sondeo de salud de Front Door en 0 % para `40.70.28.83:8888` (orchestra-ws, wsdc) y `20.122.164.195:9090` (API Gateway). Quedan fuera de la alerta de salud hasta corregir el sondeo; hacerlo antes de A-45 | ⚠️ revisar |
| 2026-12-30 16:4x | Hallazgo | `/reports-frontend/rest/api/request-map/status` en Orchestra devuelve 500 unas 2 veces por minuto (1,434 en 12 h) | ⚠️ revisar |

| 2026-12-30 17:0x | A-03 | Alerta de anomalías `anomalias-diarias`: destinatarios solo jporras y correo del CTO (se quita soporte) | ✅ |

**Límite de la alerta:** avisa cuando el script corre y falla. No avisa si el cron deja de ejecutarse; si la VM
se apaga, avisa `alerta-resource-health-vms-prod`.

**Costo real esperado del backup:** `vm-sql-server` usa ≈ 5 GB (3.6 GB de sistema + 1.4 GB de datos), así que su
instancia protegida es de 5 USD y no de 10. Si las demás VMs también usan menos de 50 GB, el backup quedará
cerca del mínimo (≈ 30 USD/mes en vez de ≈ 54). Se confirma en el vault a las 48 h.

**Pendiente de la fase 0:**
- A-02 capa 2b: archivado de WAL con reinicio de PostgreSQL a las 20:00 hora de Costa Rica (requiere token nuevo).
- A-02 2a, mejoras: soft delete de blobs y
  firewall de `stqmaticbcreus2`, que afectan a toda la cuenta y se revisan con el equipo antes de cambiarlos.
- A-02 prueba de restauración de `vm-sql-server` (día 10).
- A-01: elegir JIT o Bastion Developer (IPs variables), y luego cerrar RDP, SSH y Jenkins.
- A-04 (necesita I-4, dueños de cada carga), A-05 (I-5) y A-06.

## Criterio de cierre de la fase 0
- [ ] Ningún NSG con RDP, SSH o Jenkins abierto a `*` o `Internet`.
- [ ] Puertos de aplicación públicos justificados y documentados (I-2).
- [ ] 5 VMs con backup exitoso y una restauración probada.
- [ ] `pg_dump` diario funcionando.
- [ ] Presupuesto, anomalías y Service Health enviando a `ag-finops`.
- [ ] RGs etiquetados y políticas de herencia en cumplimiento.
- [ ] Decisión sobre la licencia SQL documentada.
