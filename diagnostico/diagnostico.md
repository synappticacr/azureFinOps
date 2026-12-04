# Diagnóstico de la infraestructura Azure — Synapptica

> **Estado:** plantilla. Se completa con el snapshot `data/snapshots/<fecha>/`.
> Cada hallazgo cita su evidencia.

## 1. Resumen ejecutivo
- Costo mensual actual: **—** · Ahorro identificado: **— / mes (— %)**, de los cuales **—** son de riesgo bajo.
- Top 3 riesgos: —
- Top 3 acciones recomendadas: —

## 2. Panorama
- Suscripciones, management groups, regiones, cantidad de recursos por tipo.
- Mapa de cargas de trabajo (ver `docs/00-contexto.md`).
- Diagrama de arquitectura de alto nivel.

## 3. Costos
### 3.1 Línea base y tendencia
### 3.2 Distribución (servicio, suscripción, RG, región, cliente/producto)
### 3.3 Cobertura de compromisos (OnDemand vs Reservation vs Savings Plan vs Spot)
### 3.4 Asignabilidad (cobertura de etiquetas)

## 4. Hallazgos por pilar (Well-Architected)

Formato de cada hallazgo:

| ID | Pilar | Hallazgo | Evidencia | Impacto | Ahorro mensual est. | Severidad |
|---|---|---|---|---|---|---|
| F-001 | Costo | _ej.: 12 discos Premium no conectados (1.5 TB)_ | `resource-graph/discos-huerfanos.json` | Pago sin uso | — | Alta |

### 4.1 Optimización de costos
### 4.2 Confiabilidad (zonas, backups, SPOF, SKUs retirados)
### 4.3 Seguridad (Secure Score, exposición pública, identidades)
### 4.4 Excelencia operativa (IaC, etiquetado, políticas, monitoreo)
### 4.5 Eficiencia de rendimiento (utilización, escalado)

## 5. Madurez FinOps (Crawl / Walk / Run)
| Capacidad | Nivel actual | Objetivo 6 meses |
|---|---|---|
| Visibilidad y asignación de costos | | |
| Presupuestos y alertas | | |
| Optimización de tarifa (compromisos, AHB) | | |
| Optimización de uso (rightsizing, scheduling) | | |
| Gobierno (políticas, etiquetas) | | |
