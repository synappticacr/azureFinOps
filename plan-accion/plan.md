# Plan de acción — Infraestructura Azure de Synapptica

- **Base:** [`diagnostico/diagnostico.md`](../diagnostico/diagnostico.md) (snapshot 2026-12-15)
- **Moneda:** USD, precio de lista Pay-As-You-Go vigente (Retail Prices API, 2026-12-15). 730 h/mes.
- **Run-rate actual:** ≈ 1,807 USD/mes · **Objetivo:** ≈ 1,422 USD/mes (−21 %) sin degradar el servicio ni frenar el crecimiento de Punto País,
  corrigiendo de paso los riesgos críticos de seguridad y backup.

## Resumen

| Fase | Plazo | Tipo de ahorro | Ahorro USD/mes | Ahorro USD/año |
|---|---|---|---|---|
| 0. Riesgos críticos y gobierno | Semana 1–2 | — (agrega ≈ 54 USD/mes de backup) | −54 | −648 |
| 1. Limpieza y quick wins | 0–30 días | Seguro (desperdicio) | 83 | 996 |
| 2. Ajuste de tamaños (rightsizing) | 30–90 días | Seguro, requiere ventana | 139 | 1,671 |
| 3. Compromisos y estructura | 60–180 días | Con compromiso de 1 año | 217 | 2,604 |
| **Total neto** | | | **≈ 385** | **≈ 4,620** |

**Palancas condicionadas (no incluidas en el total):**

| Palanca | Condición | USD/mes |
|---|---|---|
| Azure Hybrid Benefit en `vm-synapptica-prod` y `vm-frontend` | Que existan licencias Windows Server con Software Assurance (P3) | ≈ 201 |
| Ajustar tamaños de Qmatic BCR (A-20…A-23) | Que la carga real de Punto País (medida en feb 2027) deje holgura | 0–281 |
| Sacar SQL Server de `vm-synapptica-prod` a Azure SQL Database y pasar la VM a serie B | Cambio de arquitectura (A-05) | hasta ≈ 136, menos el costo de Azure SQL |
| Front Door: caché y compresión por encima de lo estimado | Logs de acceso (A-14) | 25–65 adicionales |
| **Crédito de Azure de partner (30,000 USD, vence 4 nov)** | Canjearlo y mover cargas elegibles a esa suscripción; confirmar uso permitido ([docs/05-beneficios-partner.md](../docs/05-beneficios-partner.md)) | Hasta ≈ 600 (solo internas y QA) o ≈ 1,420 (todo) mientras dure; no es ahorro estructural |
| Visual Studio Enterprise: 18 licencias sin asignar | Suscripción Pay-As-You-Go Dev/Test para QA (sin licencia Windows) | Parte de licencia Windows de QA |

> **Por qué bajó de ≈ 763 a ≈ 385 USD/mes (2026-12-16 y 2026-12-22):** el backup se recalculó con precios vigentes (≈ 54 en vez de 45) y hubo dos hechos de negocio que no se ven en las métricas.
> (1) `vm-synapptica-prod` aloja la base de datos SQL Server con días pico (p. ej., los martes): no se pasa a
> serie B. (2) **Punto País** (enero 2027) llevará Qmatic BCR a más de 3,000 citas/día y, en unos meses, a
> más de 8,000 tiquetes móviles/día en 110 sucursales: no se reduce capacidad de BCR con datos de un período de
> baja carga. Ver [Punto País](#punto-país-dimensionar-por-demanda-proyectada) y
> [ADR-0004](../decisiones/ADR-0004-dimensionar-bcr-por-demanda-proyectada.md).

> Las fases son secuenciales a propósito. **No se compran compromisos antes de ajustar tamaños**, porque
> se estaría reservando capacidad sobredimensionada. Cada ajuste de tamaño es reversible: un cambio de SKU
> con reinicio de unos minutos.

---

## Fase 0 — Riesgos críticos y gobierno (semana 1–2)

Detalle operativo (insumos, pasos, comandos, validación y rollback): [`fase-0.md`](fase-0.md).

| ID | Acción | Hallazgo | Costo / ahorro | Esfuerzo | Riesgo |
|---|---|---|---|---|---|
| A-01 | **Cerrar RDP 3389, SSH 22, Jenkins 8080 y los puertos de aplicación abiertos a `*`/Internet.** Restringir el origen a las IPs de la oficina o de una VPN. Evaluar Azure Bastion (SKU Developer sin costo, si está disponible en la región). Eliminar los NSGs huérfanos de Brasil. | F-20, F-21 | 0 | S | Bajo |
| A-02 | **Habilitar Azure Backup** (política diaria, 30 diarias + 8 semanales, LRS, vault inmutable) en `vm-sql-server`, `vm-orch-central`, `vm-frontend`, `vm-api-gw` y `portal-synapptica`. Para PostgreSQL: `pg_dump` diario y, antes de Punto País, archivado continuo de WAL (restauración a un punto en el tiempo, RPO ≈ 5 min). | F-30 | **+≈ 54/mes** (rango 40–91; detalle en `fase-0.md`) | S | Bajo |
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
| A-20 | `vm-sql-server` (PostgreSQL de BCR) | **Se mantiene D4s_v4** hasta medir Punto País | Hoy CPU prom. 0.6 %, ≈ 1.5 GB de 16, pero la carga crecerá. Se reevalúa en feb 2027 (antes: D2as_v5, −86) | 0 | 0 | — |
| A-21 | `vm-orch-central` | **Se mantiene D4s_v4** hasta medir Punto País | Orchestra central concentra la lógica de colas de las 110 sucursales; hoy p95 18 % de CPU y 50 % de memoria (antes: E2as_v5, −66) | 0 | 0 | — |
| A-22 | `vm-api-gw` | **Se mantiene; no se elimina.** Es la ruta del tiquete móvil y las citas (confirmado por el CTO, P2) | CPU p95 1 % porque esos canales aún no tienen volumen. Es el componente que recibirá el refresco de estado del tiquete móvil (40–80 solicitudes/s estimadas). Ver A-45 | 0 | 0 | — |
| A-23 | `vm-frontend` (Windows) | **Se mantiene D2s_v3** y se prueba carga antes de enero (A-41) | Atenderá citas y tiquete móvil de Punto País. Sin serie B: la carga será sostenida en horario bancario. Salir de Dv3 antes de 2029 (antes: B2as_v2, −84) | 0 | 0 | — |
| A-24 | `vm-synapptica-prod` (Windows + SQL Server) | **Se mantiene D4as_v5** (sin créditos); solo se saca Jenkins a GitHub Actions o a un runner aparte | Aloja la base de datos SQL Server con días pico (martes). Advisor: p95 de los máximos 39 % en 7 días; máx. 96 % en 30 días. B4as_v2 tiene 40 % de línea base: quedaría al límite. El ahorro de B4as_v2 (137) era casi todo licencia Windows | 0 | 0 | — |
| A-25 | `portal-synapptica` | B2as_v2 54.90 → **B2als_v2** 27.45; P4 → E4 | ≈ 1.1 GB usados de 8; CPU 0.6 %. Si es contenido estático: Static Web Apps (0–9 USD) | 29.85 | 358 | Bajo |
| A-26 | PostgreSQL `voz-bcr-pg` | **Se mantiene General Purpose D2ds_v5** y pasa a reserva de 1 año en la fase 3 (A-36) | CPU prom. 2.5 %. Burstable B2s ahorraría 80 USD, pero el tier Burstable no admite alta disponibilidad y Microsoft lo orienta a cargas de bajo tráfico; para producción de un cliente financiero se prioriza la estabilidad | 0 | 0 | — |
| A-27 | QA: `vm-orchestra`, `vm-ticket-mobile` ¹ | D4as_v4 Win → **B4as_v2** Win; D2ads_v5 Win → **B2as_v2** Win (siguen ≈ 8 h/día con las Logic Apps) | Ambientes no productivos | 79.50 | 954 | Bajo |
| A-28 | App Service `bcr-1-syn-asp` | B1 **Windows** 54.75 → **B2 Linux** 24.82 | Memoria prom. 81 % (máx. 98 %): **gana el doble de memoria**. Se combina con la migración a .NET 10 (A-06). Validar compatibilidad del SaaS Accelerator (P7) | 29.93 | 359 | Medio |
| | **Subtotal** | | | **≈ 139** | **≈ 1,671** | |

¹ **Requieren recrear la VM:** el tamaño actual (Dav4, Dadsv5) tiene disco temporal local y la serie
Bv2 no. Azure no permite redimensionar directamente entre un tamaño con disco temporal y uno sin él. Se recrea
la VM conservando el disco de SO y la NIC (≈ 30–60 min por VM). En Windows, antes hay que mover el archivo de
paginación fuera de `D:`. `portal-synapptica` (Basv2) se redimensiona en el lugar con un reinicio.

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
| portal-synapptica → B2als_v2 | 0.6 % | 0.7 % | 30 % | ×40 |
| QA vm-orchestra / vm-ticket-mobile → B4as_v2 / B2as_v2 | — | — | 40 % | Ambiente de pruebas, ≈ 8 h/día |

La serie B queda solo donde la carga es baja y no va a crecer: el portal y QA. El riesgo real es un cambio de
patrón: un proceso que se quede en CPU alta durante horas. Controles:
1. Alerta en la métrica **CPU Credits Remaining** por debajo del 30 % del máximo.
2. Antes de cambiar, revisar la CPU **por hora** de 30 días (no solo diaria) para descartar procesos nocturnos largos.
3. Si se dispara la alerta, volver al SKU no burstable (cambio de minutos).

**Dónde no se usa serie B:**
- **Bases de datos:** `vm-sql-server` (PostgreSQL de BCR), `voz-bcr-pg` y `vm-synapptica-prod` (SQL Server con
  picos los martes). Una base de datos que se queda sin créditos en un pico baja a la CPU de línea base (40 %),
  y eso se traduce en consultas lentas y bloqueos justo en el momento de mayor uso.
- **Toda la cadena de Qmatic BCR** (`vm-frontend`, `vm-api-gw`, `vm-orch-central`, `vm-sql-server`): con Punto
  País la carga será sostenida durante el horario bancario, que es el patrón que agota los créditos.

## Punto País: dimensionar por demanda proyectada

**Dato de negocio (CTO, 2026-12-16):** desde enero 2027, Punto País permitirá reservar **más de 3,000 citas/día**.
Con la expansión a **110 sucursales**, el tiquete móvil crecerá en unos meses a **más de 8,000 tiquetes/día**.
Los 30 días medidos (15 nov – 15 dic) son un período de **baja carga** y no sirven para reducir capacidad.

**Orden de magnitud (supuestos por validar):** un 15 % del volumen diario cae en la hora pico y la espera media
es de 20 minutos.

| Indicador | Cálculo | Valor |
|---|---|---|
| Tiquetes en la hora pico | 8,000 × 15 % | ≈ 1,200/h (≈ 0.33/s) |
| Citas reservadas en la hora pico | 3,000 × 15 % | ≈ 450/h |
| Clientes esperando con el tiquete abierto | 1,200/h × 20 min | ≈ 400 simultáneos |
| Consultas de estado (refresco cada 5–10 s) | 400 / 5–10 s | ≈ 40–80 solicitudes/s hacia API Gateway → Orchestra |

Crear tiquetes y citas genera poca carga. Lo que pesa es el **refresco de estado** del tiquete móvil, que llega
a Orchestra central y a PostgreSQL. Ese volumen es manejable con los tamaños actuales si la aplicación está bien
configurada, pero **solo una prueba de carga lo confirma**.

| ID | Acción | Cuándo | Costo |
|---|---|---|---|
| A-40 | Pedir a Qmatic la guía de dimensionamiento de Orchestra, API Gateway y Mobile Ticket para 110 sucursales y 8,000 tiquetes/día | Ya | 0 |
| A-41 | **Prueba de carga** del flujo de citas y tiquete móvil al 150 % de la meta (12,000 tiquetes/día), con Azure Load Testing o k6, contra un ambiente igual a producción | Antes del lanzamiento en enero | Bajo (horas de prueba) |
| A-42 | Monitoreo de capacidad: alertas de CPU > 70 % sostenido 15 min, memoria > 85 % y latencia en Front Door y en las 4 VMs de BCR; activar VM Insights | Antes del lanzamiento | ≈ 0–10/mes (Log Analytics) |
| A-43 | **Alta disponibilidad:** hoy cada componente de BCR es una sola VM. Con 110 sucursales y un canal para el público, definir el SLA con BCR (P4). Prioridad: `vm-api-gw` (A-45), luego `vm-frontend` (2 instancias detrás de Front Door, o App Service / Container Apps con autoescalado) | Decisión en enero | +≈ 137/mes por una segunda instancia de `vm-frontend` (no incluido en el total) |
| A-45 | **`vm-api-gw`, punto único de falla del canal móvil.** Hoy recibe desde Front Door los puertos 9090 (API Gateway) y 3002 (probablemente Mobile Ticket), con una sola VM D2s_v3 (2 vCPU / 8 GB, Linux). (1) Incluirla primero en la prueba de carga (A-41). (2) Agregar una **segunda instancia D2as_v5** (2 vCPU / 8 GB, sin créditos) en el mismo origin group de Front Door, con sondeo de salud. (3) Cuando la nueva esté estable, reemplazar la D2s_v3 por otra D2as_v5: sale de la serie Dv3 (retiro 2029-09-14) y cuesta 7 USD/mes menos. Validar con Qmatic que API Gateway y Mobile Ticket admiten varias instancias activas (sesiones, caché) | Antes del lanzamiento o en enero | +≈ 63/mes (D2as_v5 Linux, eastus2; no incluido en el total) |
| A-46 | **Origen de Front Door:** el NSG `nsg-perimetro` admite tráfico desde la etiqueta `AzureFrontDoor.Backend`, que incluye los Front Door de **cualquier** cliente de Azure. Validar en `vm-api-gw` el encabezado `X-Azure-FDID` con el ID del perfil `afd-qmatic-bcr` para aceptar solo el Front Door propio | Fase 0–1 | 0 |
| A-44 | Reevaluar tamaños de BCR (A-20…A-23) con 4 semanas de carga real | Feb 2027 | — |

> **Front Door (A-14) gana prioridad:** con más usuarios móviles crece la salida de datos (hoy 2.6 TB/mes,
> 214 USD). Configurar caché y compresión antes de enero evita que ese costo escale con el volumen.

**Protocolo para cada cambio de tamaño:**
1. Backup o snapshot previo (A-02 ya cubierto).
2. Cambio de SKU fuera del horario bancario.
3. Monitoreo de CPU, créditos de CPU (serie B), memoria y latencia durante 14 días.
4. Si el p95 sostenido supera el 70 % o los créditos se agotan, se sube un tamaño.

**Sobre Azure Hybrid Benefit:** como `vm-synapptica-prod` y `vm-frontend` siguen en serie D Windows, la licencia
Windows pesa: 0.184 USD/h (134 USD/mes) y 0.092 USD/h (67 USD/mes). Si hay licencias Windows Server con Software
Assurance (P3), AHB ahorra ≈ 201 USD/mes sin tocar el rendimiento. Es la palanca más grande que queda abierta.

## Fase 3 — Compromisos y estructura (90–180 días)

| ID | Acción | USD/mes | USD/año | Esfuerzo | Riesgo |
|---|---|---|---|---|---|
| A-30 | **Savings Plan for Compute de 1 año** por ≈ **0.50 USD/hora**. El cómputo 24×7 que queda vale ≈ 0.54 USD/h a tarifa de savings plan (`vm-orch-central`, `vm-sql-server`, `vm-api-gw`, `vm-frontend`, `vm-synapptica-prod` y `portal-synapptica`). Como BCR va a crecer y no a reducirse, el compromiso es de bajo riesgo y **se puede comprar en febrero**, cuando se confirme que no hay reducciones en BCR. Se prefiere sobre reservas porque sigue aplicando si cambian SKU o región (A-31). El descuento aplica al cómputo; la licencia Windows sigue a precio de lista. Con el 100 % (0.54 USD/h) el ahorro sería ≈ 179 | 166 | 1,992 | S | Compromiso de 1 año |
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
| Tras fases 0–1 | ≈ 1,778 |
| Tras fase 2 | ≈ 1,639 |
| Tras fase 3 | **≈ 1,422** |

Esta proyección **no incluye el crecimiento de Punto País** (más cómputo, más salida de Front Door y una posible
segunda instancia, A-43). Es ahorro sobre la base actual, no el costo final.

## Riesgos del plan
| Riesgo | Mitigación |
|---|---|
| Eliminar algo que sí se usaba | Etiquetar `candidato-eliminacion`, esperar 14 días y respaldar antes de borrar |
| VM serie B sin créditos de CPU en un pico | Monitorear créditos; volver al SKU anterior es un cambio de minutos |
| Punto País supera la capacidad actual de BCR | Prueba de carga antes de enero (A-41) y alertas de capacidad (A-42). Subir de tamaño es un cambio con reinicio de minutos |
| Sobrecompra del savings plan | Comprometer menos que el cómputo 24×7 que queda (0.50 de 0.54 USD/h) y solo cuando se confirme que BCR no se reduce |
| Brecha de datos oct–nov (P1) | Si la carga corrió en otra suscripción, sumarla al alcance antes de la fase 3 |

## Seguimiento
Revisión mensual en [`seguimiento.md`](seguimiento.md): costo real vs. presupuesto, ahorro realizado por
acción y nuevas recomendaciones. Un snapshot nuevo cada mes con `scripts/collect.py`.
