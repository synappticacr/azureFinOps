# ADR-0004 — Dimensionar Qmatic BCR por demanda proyectada, no por uso histórico

- **Fecha:** 2026-12-16
- **Estado:** Aceptada (pendiente de validar con prueba de carga)
- **Decisores:** CTO de Synapptica

## Contexto
Las métricas de 30 días (15 nov – 15 dic 2026) muestran a las VMs de Qmatic BCR con CPU de 0.6 % a 3.3 % y
llevaron a proponer reducirlas (A-20…A-23, ≈ 281 USD/mes). El CTO informó que en enero 2027 sale **Punto País**:
más de 3,000 citas/día y, en unos meses, más de 8,000 tiquetes móviles/día en 110 sucursales. También que
`vm-synapptica-prod` aloja SQL Server con días pico (martes). El período medido es de baja carga.

## Decisión
1. No reducir ni pasar a serie B ninguna VM de la cadena de Qmatic BCR (`vm-frontend`, `vm-api-gw`,
   `vm-orch-central`, `vm-sql-server`) ni `vm-synapptica-prod`.
2. No usar serie B (créditos de CPU) en servidores de base de datos de producción.
3. Hacer una prueba de carga al 150 % de la meta antes del lanzamiento y reevaluar tamaños con 4 semanas de
   carga real (febrero 2027).
4. Comprar el Savings Plan sobre el cómputo actual de BCR, porque esa base no se va a reducir.

## Consecuencias
- El ahorro neto confirmado baja de ≈ 763 a ≈ 394 USD/mes. Quedan palancas condicionadas: AHB (≈ 201),
  tamaños de BCR según la carga real (0–281) y sacar SQL Server a PaaS.
- El costo de BCR probablemente **suba** con Punto País (cómputo, salida de Front Door, alta disponibilidad).
  La optimización de Front Door (A-14) y las alertas de presupuesto (A-03) pasan a ser previas al lanzamiento.
