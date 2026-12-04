# ADR-0001 — Recolección de datos de solo lectura ejecutada desde Azure Cloud Shell

- **Estado:** Aceptada (propuesta inicial; ratificar con el CTO)
- **Fecha:** 2026-12-04

## Contexto
El análisis requiere inventario, costos, métricas y recomendaciones de todas las suscripciones. El entorno cloud
de Claude Code no tiene salida de red hacia `management.azure.com` y no debe custodiar credenciales de Azure.
Se busca un proceso repetible (mensual) y auditable.

## Decisión
1. Un único recolector (`scripts/collect.py`) en Python con librería estándar, que usa el token de Azure CLI
   del usuario y **solo invoca APIs de lectura/consulta** (Resource Graph, Cost Management Query, Azure Monitor
   Metrics, listados de Billing/Reservations).
2. Se ejecuta en **Azure Cloud Shell** por una persona con roles de lectura (ver `docs/02-solicitud-de-accesos.md`).
3. Las consultas KQL viven como archivos versionados (`queries/resource-graph/`), una por dataset.
4. Los snapshots se versionan en este repositorio **privado** en `data/snapshots/<fecha>/` para comparar en el tiempo.

## Consecuencias
- (+) Ninguna credencial sale del tenant; mínimo privilegio; trazabilidad de qué se consultó.
- (+) Reproducible: el mismo comando genera el snapshot de cada mes.
- (−) El snapshot contiene nombres de recursos, IPs, usuarios administradores de VMs y etiquetas. El repositorio
  debe permanecer **privado** con acceso restringido.
- (−) Para análisis iterativo en vivo se puede pasar a la opción B (equipo del CTO conectado) sin cambiar el script.

## Alternativas descartadas
- **Service principal con secreto en el entorno de Claude**: mayor riesgo y gestión de secretos para un assessment puntual.
- **Herramientas de terceros (SaaS FinOps)**: requieren dar acceso a un proveedor externo; se puede evaluar en la fase Operate.
