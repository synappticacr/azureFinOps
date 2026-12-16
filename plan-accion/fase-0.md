# Fase 0 — Riesgos críticos y gobierno (semanas 1–2)

- **Objetivo:** cerrar las exposiciones de seguridad, garantizar que la producción se pueda recuperar y
  poner las bases de control de costos **antes** de tocar tamaños.
- **Costo:** ≈ +45 USD/mes (backups). Todo lo demás es configuración sin costo.
- **Quién ejecuta:** el equipo de Synapptica desde Cloud Shell/portal, o Claude con un token nuevo y
  **aprobación explícita por acción** (regla 1 de `CLAUDE.md`).
- Precios: Azure Retail Prices API, 2026-12-16.

## Insumos que necesito del CTO antes de empezar

| # | Insumo | Para |
|---|---|---|
| I-1 | IPs públicas fijas desde donde se administra: oficina, casas del equipo, VPN | A-01 |
| I-2 | Qué puertos de aplicación **deben** ser públicos y para quién (p. ej., ¿BCR o Caja de ANDE consumen 4000, 8080 o 9090 en QA?) | A-01 |
| I-3 | Correo(s) o grupo para alertas de costo y salud del servicio | A-03 |
| I-4 | Dueño de cada carga (para la etiqueta `owner`) | A-04 |
| I-5 | ¿La base SQL de `vm-synapptica-prod` tiene datos productivos? ¿Cuánto pesa? | A-05 |
| I-6 | Ventana permitida para cambios en producción de BCR | A-02, fase 2 |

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

**Alternativas de acceso administrativo, sin abrir puertos:**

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

**Situación:** solo `vm-synapptica-prod` tiene backup. Sin backup: `vm-sql-server` (PostgreSQL de Qmatic BCR en
`disk-pg-data`), `vm-orch-central`, `vm-frontend`, `vm-api-gw` y `portal-synapptica`.

**Diseño**
- Un Recovery Services vault **por región** (el vault debe estar en la misma región que la VM):
  `rsv-prod-eus2` (eastus2) y `rsv-portal-ncus` (northcentralus).
- Redundancia **LRS**, configurada **antes** de proteger la primera VM (después no se puede cambiar).
- Política: diaria a las 02:00 hora de Costa Rica, retención de 30 diarias + 8 semanales, instant restore de 2 días.
- PostgreSQL: el backup de VM es consistente a nivel de sistema de archivos, no de base de datos. Por eso
  se agrega `pg_dump` diario (cron en `vm-sql-server`) a un contenedor de `stqmaticbcreus2` con regla de
  ciclo de vida de 30 días. Con eso hay una copia lógica restaurable en minutos.

```bash
az backup vault create -g rg-qmatic-bcr-eus2 -n rsv-prod-eus2 -l eastus2
```
```bash
az backup vault backup-properties set -g rg-qmatic-bcr-eus2 -n rsv-prod-eus2 --backup-storage-redundancy LocallyRedundant
```
```bash
for vm in vm-sql-server vm-orch-central vm-frontend vm-api-gw; do az backup protection enable-for-vm -g rg-qmatic-bcr-eus2 --vault-name rsv-prod-eus2 --vm $vm --policy-name <POLITICA>; done
```

**Costo estimado** (lista, eastus2): instancia protegida de 10 USD/mes por VM de 50–500 GB (5 USD por VM de
hasta 50 GB) + almacenamiento LRS a 0.0224 USD/GB-mes.

| VM | Disco | USD/mes |
|---|---|---|
| vm-sql-server | 128 + 64 GB | 10 |
| vm-orch-central | 128 GB | 10 |
| vm-frontend | 128 GB | 10 |
| vm-api-gw | 32 GB | 5 |
| portal-synapptica | 32 GB | 5 |
| Almacenamiento y snapshots (estimado) | | ≈ 5 |
| **Total** | | **≈ 45** |

- **Validación:** primer backup completo de cada VM y una **restauración de prueba** de `vm-sql-server` en una
  VNet aislada, verificando que PostgreSQL levanta y que el `pg_dump` restaura.
- **Riesgo:** nulo para el servicio (el snapshot no detiene la VM).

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

## Criterio de cierre de la fase 0
- [ ] Ningún NSG con RDP, SSH o Jenkins abierto a `*` o `Internet`.
- [ ] Puertos de aplicación públicos justificados y documentados (I-2).
- [ ] 5 VMs con backup exitoso y una restauración probada.
- [ ] `pg_dump` diario funcionando.
- [ ] Presupuesto, anomalías y Service Health enviando a `ag-finops`.
- [ ] RGs etiquetados y políticas de herencia en cumplimiento.
- [ ] Decisión sobre la licencia SQL documentada.
