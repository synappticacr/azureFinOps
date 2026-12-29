# azureFinOps — Assessment de infraestructura Azure de Synapptica

Repositorio de trabajo para **analizar toda la infraestructura cloud de Synapptica en Azure**, producir un
**diagnóstico** (costos, arquitectura, seguridad, operación) y un **plan de acción priorizado** con foco en
**optimización de costos (FinOps)** sin degradar confiabilidad ni seguridad.

Todo el contexto del análisis vive aquí: objetivos, supuestos, datos recolectados, hallazgos, decisiones y avance.

## Estado

| Fase | Estado | Entregable |
|---|---|---|
| 0. Preparación (repo, metodología, recolector) | ✅ Completo | Este repositorio |
| 1. Accesos e información de negocio | 🟡 Accesos OK (sin lectura de reservas); cuestionario pendiente | [`docs/02-solicitud-de-accesos.md`](docs/02-solicitud-de-accesos.md), [`docs/03-cuestionario-cto.md`](docs/03-cuestionario-cto.md) |
| 2. Recolección (snapshot) | ✅ 2026-12-15 | [`data/snapshots/2026-12-15/RESUMEN.md`](data/snapshots/2026-12-15/RESUMEN.md) |
| 3. Diagnóstico | ✅ 2026-12-15 | [`diagnostico/diagnostico.md`](diagnostico/diagnostico.md) |
| 4. Plan de acción | ✅ 2026-12-15 (pendiente de aprobación) | [`plan-accion/plan.md`](plan-accion/plan.md) |
| 4.2 ADR-0004: Qmatic BCR por demanda proyectada (Punto País) | ✅ 2026-12-16 | [`decisiones/ADR-0004-dimensionar-bcr-por-demanda-proyectada.md`](decisiones/ADR-0004-dimensionar-bcr-por-demanda-proyectada.md) |
| 5. Ejecución fase 0 | 🟡 En curso desde 2026-12-29: A-03 y backup de VMs (A-02) hechos | [`plan-accion/fase-0.md`](plan-accion/fase-0.md#registro-de-ejecución) |
| — Beneficios de partner (crédito 30,000 USD, VS Enterprise) | 🟡 Por confirmar términos | [`docs/05-beneficios-partner.md`](docs/05-beneficios-partner.md) |
| 4.1 Detalle fase 0 | ✅ 2026-12-16 (pendiente de aprobación por acción) | [`plan-accion/fase-0.md`](plan-accion/fase-0.md) |
| — Página web del diagnóstico | ✅ 2026-12-15 | `site/index.html` (artifact privado en claude.ai: https://claude.ai/artifact/UHzj7RWzk5xhk9rGgMLQyJ) |
| 5. Ejecución y seguimiento (FinOps continuo) | ⏳ Pendiente | `plan-accion/seguimiento.md` |

## Estructura

```
.
├── CLAUDE.md                     # Contexto e instrucciones para sesiones de Claude Code
├── docs/
│   ├── 00-contexto.md            # Qué sabemos de Synapptica y su plataforma (hechos vs. supuestos)
│   ├── 01-alcance-y-metodologia.md
│   ├── 02-solicitud-de-accesos.md  # Qué accesos se necesitan y cómo otorgarlos (mínimo privilegio)
│   ├── 03-cuestionario-cto.md    # Información de negocio que no está en Azure
│   └── 04-palancas-de-optimizacion.md  # Checklist FinOps por servicio
├── queries/resource-graph/*.kql  # Consultas de Azure Resource Graph (una por dataset)
├── scripts/
│   ├── collect.py                # Recolector de SOLO LECTURA (Python stdlib + az CLI)
│   └── summarize.py              # Genera RESUMEN.md de un snapshot
├── data/snapshots/<fecha>/       # Datos crudos recolectados (versionados)
├── diagnostico/                  # Informe de diagnóstico
├── plan-accion/                  # Plan priorizado y seguimiento
└── decisiones/                   # ADRs del proceso de análisis
```

## Cómo generar un snapshot (5 minutos, en Azure Cloud Shell)

1. Abrir <https://shell.azure.com> (Bash) con una cuenta que tenga los roles de
   [`docs/02-solicitud-de-accesos.md`](docs/02-solicitud-de-accesos.md).
2. Clonar este repo y ejecutar:

```bash
git clone https://github.com/synappticacr/azureFinOps.git && cd azureFinOps
```

```bash
python3 scripts/collect.py --months 12
```

```bash
python3 scripts/summarize.py data/snapshots/$(date +%F)
```

3. Subir el resultado (`git add data/snapshots && git commit && git push`) o descargar el `.tar.gz`
   generado en `data/snapshots/` y adjuntarlo.

El recolector **solo lee**: no crea, modifica ni borra recursos. Ver detalle en
[`decisiones/ADR-0001-recoleccion-solo-lectura.md`](decisiones/ADR-0001-recoleccion-solo-lectura.md).

## Principios

- **Datos antes que opiniones**: cada hallazgo referencia el dataset del snapshot que lo respalda.
- **Ahorro con riesgo controlado**: ninguna acción baja confiabilidad/seguridad sin decisión explícita.
- **Mínimo privilegio**: la recolección usa roles de lectura únicamente.
- **Sin secretos en el repo**: ni llaves, ni connection strings, ni tokens.
