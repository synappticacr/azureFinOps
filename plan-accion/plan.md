# Plan de acción — Infraestructura Azure de Synapptica

- **Base:** [`diagnostico/diagnostico.md`](../diagnostico/diagnostico.md) (snapshot 2026-12-15)
- **Moneda:** USD, precio de lista Pay-As-You-Go vigente (Retail Prices API, 2026-12-15). 730 h/mes.
- **Run-rate actual:** ≈ 1,807 USD/mes · **Objetivo:** ≈ 1,045 USD/mes (−42 %) sin degradar el servicio,
  corrigiendo de paso los riesgos críticos de seguridad y backup.

## Resumen

| Fase | Plazo | Tipo de ahorro | Ahorro USD/mes | Ahorro USD/año |
|---|---|---|---|---|
| 0. Riesgos críticos y gobierno | Semana 1–2 | — (agrega ≈ 45 USD/mes de backup) | −45 | −540 |
| 1. Limpieza y quick wins | 0–30 días | Seguro (desperdicio) | 83 | 996 |
| 2. Ajuste de tamaños (rightsizing) | 30–90 días | Seguro, requiere ventana | 557 | 6,684 |
| 3. Compromisos y estructura | 90–180 días | Con compromiso de 1 año | 168 | 2,016 |
| **Total neto** | | | **≈ 763** | **≈ 9,160** |

> Las fases son secuenciales a propósito. **No se compran compromisos antes de ajustar tamaños**, porque
> se estaría reservando capacidad sobredimensionada. Cada ajuste de tamaño es reversible: un cambio de SKU
> con reinicio de unos minutos.

---

## Fase 0 — Riesgos críticos y gobierno (semana 1–2)

Detalle operativo (insumos, pasos, comandos, validación y rollback): [`fase-0.md`](fase-0.md).

| ID | Acción | Hallazgo | Costo / ahorro | Esfuerzo | Riesgo |
|---|---|---|---|---|---|
| A-01 | **Cerrar RDP 3389, SSH 22, Jenkins 8080 y los puertos de aplicación abiertos a `*`/Internet.** Restringir el origen a las IPs de la oficina o de una VPN. Evaluar Azure Bastion (SKU Developer sin costo, si está disponible en la región). Eliminar los NSGs huérfanos de Brasil. | F-20, F-21 | 0 | S | Bajo |
| A-02 | **Habilitar Azure Backup** (política diaria, retención de 30 días, almacenamiento LRS) en `vm-sql-server`, `vm-orch-central`, `vm-frontend`, `vm-api-gw` y `portal-synapptica`. Para PostgreSQL, sumar además `pg_dump` programado a Storage. | F-30 | **+≈ 45/mes** (estimado: instancia protegida + almacenamiento) | S | Bajo |
| A-03 | Crear **presupuesto** en `Synapptica-Qmatic` (2,000 USD/mes, alertas al 80/100/120 %), **alertas de anomalías** de Cost Management y **alertas de Service Health**. | F-43, F-34 | 0 | S | Bajo |
| A-04 | Definir la **taxonomía de etiquetas** (`cliente`, `producto`, `ambiente`, `owner`, `centro-costo`), etiquetar los RGs y aplicar Azure Policy *Inherit a tag from the resource group*. | F-42 | 0 | S | Bajo |
| A-05 | **Regularizar la licencia de SQL Server** en `vm-synapptica-prod` (pregunta P3). Opciones: SQL Express si cumple los límites (10 GB por base), Azure SQL Database o licencia Standard. | F-32 | Puede **subir** el costo si se requiere Standard | M | Cumplimiento |
| A-06 | Plan para migrar `bcr-1-syn-admin` y `bcr-1-syn-portal` de .NET 8 a **.NET 10 LTS** (se combina con A-28). | F-23 | 0 | M | Medio |

## Fase 1 — Limpieza y quick wins (0–30 días)

| ID | Acción | Hallazgo | USD/mes | USD/año | Esfuerzo | Riesgo |
|---|---|---|---|---|---|---|
| A-10 | Eliminar los restos de `brazilsouth`: 3 IPs públicas, 10 snapshots, `stqmaticbcrsetup` (respaldar antes si tiene datos), `kv-qmatic-bcr`, VNet y NSGs. Eliminar también `vnet-synapptica-IPv4` (IP sin asociar), los snapshots `*-base` de `eastus2` (conservar `*-final` 30 días) y los RGs vacíos. | F-12 | 20 | 240 | S | Bajo |
| A-11 | Container Apps: `voz-bcr-worker` a `minReplicas: 0` con regla KEDA (cola o cron); evaluar `voz-bcr-web` en 0. Mantener `voz-bcr-api` en 1 por latencia. | F-13 | 15 | 180 | S | Bajo |
| A-12 | Vault de backup de `vm-synapptica-prod`: pasar de GRS a LRS (requiere crear un vault nuevo y re-proteger la VM), salvo que se exija DR geográfico. | F-14 | 13 | 156 | M | Bajo |
| A-13 | SQL Database `bcr-1-synAMPSaaSDB` de S0 a Basic (si la base pesa menos de 2 GB). | F-15 | 10 | 120 | S | Bajo |
| A-14 | **Front Door:** activar logs de acceso por 7 días y obtener el top de URLs por bytes. Luego: reglas de caché para estáticos y multimedia, compresión, y `Cache-Control` en el origen. | F-11 | 25–90 (en el total se usa 25) | 300–1,080 | M | Bajo |
| | **Subtotal** | | **83** | **996** | | |

## Fase 2 — Ajuste de tamaños (30–90 días, con ventana de mantenimiento)

Precios de lista mensuales (730 h). Al cambiar de SKU se aprovecha para pasar el disco de SO de Premium a Standard SSD.

| ID | Recurso | Actual → propuesto | Fundamento (30 días) | USD/mes | USD/año | Riesgo |
|---|---|---|---|---|---|---|
| A-20 | `vm-sql-server` (PostgreSQL de BCR) | D4s_v4 140.16 → **D2as_v5** 62.78 (sin créditos); P10 → E10 | CPU prom. 0.6 %, p95 5 %; ≈ 1.5 GB usados de 16. Base de datos de cliente: se elige un SKU **no burstable**; B2as_v2 ahorraría solo 8 USD más | 85.70 | 1,028 | Bajo |
| A-21 | `vm-orch-central` | D4s_v4 140.16 → **E2as_v5** 82.49 (16 GB); P10 → E10 | CPU p95 18 % de 4 vCPU (≈ 36 % en 2); memoria p95 50 %. Alternativa conservadora: B4as_v2 (31 USD de ahorro) | 65.99 | 792 | Medio |
| A-22 | `vm-api-gw` ¹ | D2s_v3 70.08 → **B2als_v2** 27.45; P4 → E4. **Eliminar** si P2 confirma que no se usa | CPU p95 1 %, memoria p95 17 % | 45.03 (74.88 si se elimina) | 540 | Bajo |
| A-23 | `vm-frontend` (Windows) ¹ | D2s_v3 137.24 → **B2as_v2** 61.61; P10 → E10 | CPU prom. 2.3 % con picos; ≈ 2.8 GB usados de 8. Sale de la serie Dv3 (retiro 2029) | 83.95 | 1,007 | Medio |
| A-24 | `vm-synapptica-prod` (Windows + SQL) | D4as_v5 259.88 → **B4as_v2** 123.37 (16 GB) | CPU prom. 9 %, p95 39 %; memoria p95 73 %. **Antes, sacar Jenkins** a GitHub Actions o a un runner aparte, para que los builds no consuman créditos de CPU | 136.51 | 1,638 | Medio |
| A-25 | `portal-synapptica` | B2as_v2 54.90 → **B2als_v2** 27.45; P4 → E4 | ≈ 1.1 GB usados de 8; CPU 0.6 %. Si es contenido estático: Static Web Apps (0–9 USD) | 29.85 | 358 | Bajo |
| A-26 | PostgreSQL `voz-bcr-pg` | **Se mantiene General Purpose D2ds_v5** y pasa a reserva de 1 año en la fase 3 (A-36) | CPU prom. 2.5 %. Burstable B2s ahorraría 80 USD, pero el tier Burstable no admite alta disponibilidad y Microsoft lo orienta a cargas de bajo tráfico; para producción de un cliente financiero se prioriza la estabilidad | 0 | 0 | — |
| A-27 | QA: `vm-orchestra`, `vm-ticket-mobile` ¹ | D4as_v4 Win → **B4as_v2** Win; D2ads_v5 Win → **B2as_v2** Win (siguen ≈ 8 h/día con las Logic Apps) | Ambientes no productivos | 79.50 | 954 | Bajo |
| A-28 | App Service `bcr-1-syn-asp` | B1 **Windows** 54.75 → **B2 Linux** 24.82 | Memoria prom. 81 % (máx. 98 %): **gana el doble de memoria**. Se combina con la migración a .NET 10 (A-06). Validar compatibilidad del SaaS Accelerator (P7) | 29.93 | 359 | Medio |
| | **Subtotal** | | | **≈ 557** | **≈ 6,684** | |

¹ **Requieren recrear la VM:** el tamaño actual (Dsv3, Dav4, Dadsv5) tiene disco temporal local y la serie
Bv2 no. Azure no permite redimensionar directamente entre un tamaño con disco temporal y uno sin él. Se recrea
la VM conservando el disco de SO y la NIC (≈ 30–60 min por VM). En Windows, antes hay que mover el archivo de
paginación fuera de `D:`. Las demás VMs (Dsv4, Dasv5, Basv2) se redimensionan en el lugar con un reinicio.

### ¿La serie B afecta el rendimiento en producción?

La serie Bv2 entrega el 100 % de la CPU mientras tenga **créditos**. Acumula créditos cuando usa menos que su
**línea base** y los gasta cuando usa más. Si los créditos se agotan, la CPU queda limitada a la línea base:
ese es el único escenario en que el rendimiento baja. La memoria, el disco y la red no usan créditos.

| SKU | vCPU / RAM | Línea base | Créditos ganados/h | Máximo acumulable | Ráfaga al 100 % con el banco lleno |
|---|---|---|---|---|---|
| B2als_v2 | 2 / 4 GB | 30 % | 36 | 864 | ≈ 14 h |
| B2as_v2 | 2 / 8 GB | 40 % | 48 | 1,152 | ≈ 16 h |
| B4as_v2 | 4 / 16 GB | 40 % | 96 | 2,304 | ≈ 16 h |

Uso medido (30 días) contra la línea base del SKU propuesto:

| VM | CPU promedio | Peor día (p95 del promedio diario) | Línea base propuesta | Margen |
|---|---|---|---|---|
| vm-synapptica-prod → B4as_v2 | 9.1 % | 20.1 % | 40 % | ×2 en el peor día |
| vm-frontend → B2as_v2 | 2.3 % | 3.6 % | 40 % | ×11 |
| vm-api-gw → B2als_v2 | 1.0 % | 1.1 % | 30 % | ×27 |
| portal-synapptica → B2als_v2 | 0.6 % | 0.7 % | 30 % | ×40 |

Ninguna se acerca a su línea base ni siquiera en su peor día, así que el banco de créditos se mantiene lleno y
los picos de minutos (hasta 99 %) se cubren con holgura. **El riesgo real es un cambio de patrón**: un proceso
que se quede en CPU alta durante horas, como los builds de Jenkins, que por eso salen de `vm-synapptica-prod`
antes del cambio. Controles:
1. Alerta en la métrica **CPU Credits Remaining** por debajo del 30 % del máximo.
2. Antes de cambiar, revisar la CPU **por hora** de 30 días (no solo diaria) para descartar procesos nocturnos largos.
3. Si se dispara la alerta, volver al SKU no burstable (cambio de minutos).

**Dónde no se usa serie B:** bases de datos de clientes (A-20 pasa a D2as_v5; A-26 se mantiene en General
Purpose) y `vm-orch-central` (E2as_v5, por memoria). Ahí la diferencia de ahorro es pequeña frente al riesgo.

**Protocolo para cada cambio de tamaño:**
1. Backup o snapshot previo (A-02 ya cubierto).
2. Cambio de SKU fuera del horario bancario.
3. Monitoreo de CPU, créditos de CPU (serie B), memoria y latencia durante 14 días.
4. Si el p95 sostenido supera el 70 % o los créditos se agotan, se sube un tamaño.

**Sobre Azure Hybrid Benefit:** si hay licencias Windows Server con Software Assurance (P3), en la serie B el
recargo de licencia es pequeño (≈ 7–14 USD/mes por VM), así que el ahorro de AHB es menor. Si se decide **no**
ajustar tamaños, AHB sobre las VMs Windows actuales ahorraría ≈ 270 USD/mes.

## Fase 3 — Compromisos y estructura (90–180 días)

| ID | Acción | USD/mes | USD/año | Esfuerzo | Riesgo |
|---|---|---|---|---|---|
| A-30 | **Savings Plan for Compute de 1 año** (ahorro hasta ≈ 117 si se compromete el 100 % del cómputo ajustado; ≈ 107 con 0.30 USD/h) por ≈ **0.30 USD/hora** (algo menos que el cómputo 24×7 ya ajustado: `vm-orch-central`, `vm-sql-server`, `vm-api-gw`, `portal-synapptica`, `vm-frontend` y `vm-synapptica-prod`). Se prefiere sobre reservas porque sigue aplicando si cambian SKU o región durante la consolidación (A-31). Con reservas de 1 año el ahorro sería ≈ 144 USD/mes, pero son menos flexibles. | 117 | 1,404 | S | Compromiso de 1 año |
| A-36 | **Reserva de 1 año** para PostgreSQL Flexible General Purpose Ddsv5, 2 vCore, eastus2 (`voz-bcr-pg`), según Advisor | 51 | 622 | S | Compromiso de 1 año |
| A-31 | **Consolidar en una región principal (`eastus2`):** mover `vm-synapptica-prod`, `bcr-1-syn`, QA Orchestra y el portal desde `westus2` y `northcentralus`. Reduce latencia desde Costa Rica, transferencia entre regiones y complejidad de red. | Neutro (menor transferencia) | — | L | Medio |
| A-32 | **Organizar suscripciones por ambiente** (prod-clientes, no-prod, interna) bajo un management group. Usar suscripciones **Dev/Test** para QA si hay suscripciones de Visual Studio (sin cargo de licencia Windows). Revisar si la "MCPP Subscription" tiene créditos del programa de partners (P6). | Variable | — | M | Bajo |
| A-33 | **IaC (Bicep o Terraform) + pipelines** para Qmatic BCR y Voz en Acción, con políticas de SKUs y regiones permitidas. | 0 | — | L | Bajo |
| A-34 | Activar Defender CSPM (base gratuita) y evaluar **Defender for Servers P1** en las VMs de producción. | +≈ 5/VM/mes si se activa | — | S | Bajo |
| A-35 | Actualizar clientes y SDKs de Key Vault a API ≥ 2026-02-01 (retiro 2027-02-27) y revisar las funciones de ACS en retiro (2028-09-30). | 0 | — | S | Bajo |

---

## Proyección

| Hito | Run-rate estimado (USD/mes) |
|---|---|
| Hoy | ≈ 1,807 |
| Tras fases 0–1 | ≈ 1,770 |
| Tras fase 2 | ≈ 1,212 |
| Tras fase 3 | **≈ 1,045** |

## Riesgos del plan
| Riesgo | Mitigación |
|---|---|
| Eliminar algo que sí se usaba | Etiquetar `candidato-eliminacion`, esperar 14 días y respaldar antes de borrar |
| VM serie B sin créditos de CPU en un pico | Monitorear créditos; volver al SKU anterior es un cambio de minutos |
| Burstable en PostgreSQL de producción | Probar en una ventana con carga real; B2ms como punto intermedio |
| Sobrecompra del savings plan | Comprometer menos que el mínimo observado y solo después de la fase 2 |
| Brecha de datos oct–nov (P1) | Si la carga corrió en otra suscripción, sumarla al alcance antes de la fase 3 |

## Seguimiento
Revisión mensual en [`seguimiento.md`](seguimiento.md): costo real vs. presupuesto, ahorro realizado por
acción y nuevas recomendaciones. Un snapshot nuevo cada mes con `scripts/collect.py`.
