# ADR-0005 — Ejecución de cambios en Azure durante la fase 0

- **Fecha:** 2026-12-29
- **Estado:** Aceptada
- **Decisores:** CTO de Synapptica

## Contexto
ADR-0001 y ADR-0003 definieron una recolección **solo de lectura**. El 2026-12-29 el CTO aprobó iniciar la
fase 0 (seguridad, backup y gobierno) y entregó un token de ARM con permisos de escritura, de corta duración,
guardado como network secret del entorno (nunca en el chat ni en el repositorio).

## Decisión
1. Claude ejecuta desde la sesión cloud **solo las acciones de la fase 0 aprobadas** y documentadas en
   `plan-accion/fase-0.md`. Lo que no esté ahí, o cambie de diseño, requiere una nueva aprobación.
2. Primero las acciones **sin impacto en el servicio** (alertas, presupuesto, vaults, backup). Las que
   cortan o pueden cortar algo (cerrar puertos, reiniciar PostgreSQL) se hacen en la ventana acordada y con
   aviso previo.
3. Cada recurso creado lleva etiquetas (`cliente`, `producto`, `ambiente`, `owner`) y queda registrado en
   el registro de ejecución de `plan-accion/fase-0.md`.
4. Antes de cada cambio se lee el estado actual; después se verifica el resultado.

## Consecuencias
- La regla 1 de `CLAUDE.md` sigue vigente: fuera de lo aprobado, solo lectura.
- El token vence en ≈ 60–90 min; para continuar se pide uno nuevo con el formulario seguro.
