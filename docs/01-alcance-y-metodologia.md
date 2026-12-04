# 01 — Alcance y metodología

## Alcance
- **Incluido**: todas las suscripciones Azure del tenant de Synapptica (producción, QA, desarrollo, sandbox),
  facturación y compromisos (reservas / savings plans), red, identidad a nivel de RBAC, monitoreo, backup,
  seguridad (Defender for Cloud, Azure Policy).
- **Excluido (salvo que se pida)**: licenciamiento Microsoft 365, revisión de código de aplicaciones,
  pruebas de penetración, infraestructura on‑premises u otras nubes (se documentan si interactúan con Azure).

## Marcos de referencia
| Marco | Uso en el assessment |
|---|---|
| **Azure Well-Architected Framework (WAF)** | Los 5 pilares estructuran el diagnóstico: Optimización de costos, Confiabilidad, Seguridad, Excelencia operativa, Eficiencia de rendimiento. |
| **FinOps Framework (FinOps Foundation)** | Fases *Inform → Optimize → Operate* y modelo de madurez *Crawl / Walk / Run* para el plan. |
| **Cloud Adoption Framework (CAF)** | Landing zones, management groups, convenciones de nombres y etiquetado, gobierno. |
| **Microsoft FinOps toolkit / FOCUS** | Exportaciones de costos en formato FOCUS y reportes para la operación continua. |

## Fases
| Fase | Actividades | Salida |
|---|---|---|
| 1. Accesos y entrevista | Otorgar roles de lectura; cuestionario de negocio. | Accesos, `docs/00-contexto.md` actualizado |
| 2. Recolección | `scripts/collect.py` (inventario ARG, costos 12 meses, Advisor, Defender, Policy, métricas 30 días). | `data/snapshots/<fecha>/` |
| 3. Análisis | Línea base de costos, asignación por carga/cliente, desperdicio, rightsizing, cobertura de compromisos, riesgos (retiros de SKU, SPOF, seguridad). | `diagnostico/diagnostico.md` |
| 4. Plan | Priorización por ahorro × esfuerzo × riesgo; roadmap 30/90/180 días; modelo FinOps continuo. | `plan-accion/plan.md` |
| 5. Seguimiento | Revisión mensual: ahorro realizado vs. estimado, nuevas anomalías. | `plan-accion/seguimiento.md` |

## Análisis de costos — qué se mide
1. **Línea base**: costo mensual real y amortizado, por suscripción, servicio, RG, región y recurso.
2. **Tendencia y anomalías**: variación mes a mes y saltos diarios (90 días).
3. **Asignación (showback)**: costo por cliente/producto/ambiente (depende del etiquetado).
4. **Desperdicio**: recursos huérfanos, planes vacíos, VMs detenidas sin desasignar, snapshots antiguos,
   IPs públicas sin uso, logs sin límite.
5. **Rightsizing**: utilización p95 vs. capacidad (VMs, App Service Plans, SQL, PostgreSQL/MySQL, AKS, Redis).
6. **Tarifa**: cobertura de Reservations / Savings Plan, Azure Hybrid Benefit, precios Dev/Test,
   Spot, región más económica compatible con requisitos.
7. **Arquitectura**: oportunidades de PaaS/serverless, consolidación, autoscaling, scheduling fuera de horario.

## Criterios de priorización
Cada acción se califica en:
- **Ahorro mensual estimado** (moneda de facturación).
- **Esfuerzo**: S (< 1 día), M (1–5 días), L (> 1 semana).
- **Riesgo**: Bajo (sin impacto en servicio), Medio (requiere ventana / prueba), Alto (cambio de arquitectura).
- **Reversibilidad**: reversible / compromiso 1 año / compromiso 3 años.

Orden: primero desperdicio (ahorro alto, riesgo bajo), luego rightsizing, luego compromisos sobre la base ya
optimizada (nunca comprar reservas antes de ajustar tamaños), y al final cambios de arquitectura.
