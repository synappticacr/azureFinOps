# ADR-0002 — Línea base de costo y fuente de precios para el diagnóstico

- **Estado:** Aceptada
- **Fecha:** 2026-12-15

## Contexto
El snapshot 2026-12-15 no tiene registros de costo entre el 2026-10-02 y el 2026-11-22 en ninguna suscripción
visible. Durante ese período Qmatic BCR se migró de `brazilsouth` a `eastus2`. Por eso los meses de octubre y
noviembre no son representativos, y los datasets del "último mes completo" (noviembre) solo cubren 8 días.

## Decisión
1. **Línea base = período estable 2026-11-23 → 2026-12-14 (22 días), llevado a mes con el factor 30.42/22.**
   Se descargó el desglose por recurso, por medidor y por cantidades de red para ese período
   (`costos/<sub>/top-recursos|medidores|red-cantidades/2026-11-23_a_2026-12-14.json`).
2. **Precios de los escenarios = Azure Retail Prices API** (lista Pay-As-You-Go, USD, 730 h/mes), consultada el
   2026-12-15 y guardada en `data/snapshots/2026-12-15/precios/`. Las cifras de Advisor solo se usan como
   referencia, porque duplican escenarios y no son sumables.
3. El ahorro se reporta neto, descontando el costo de los controles faltantes (backups).

## Consecuencias
- Si la pregunta P1 revela que la carga corrió en otra suscripción o tenant, hay que ampliar el alcance y recalcular.
- Si existen precios negociados (descuentos de partner o MACC), el ahorro absoluto cambia pero el porcentaje se mantiene.
