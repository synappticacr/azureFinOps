# ADR-0003 — Recolección desde la sesión cloud de Claude con token inyectado por el proxy

- **Estado:** Aceptada (complementa ADR-0001)
- **Fecha:** 2026-12-15

## Contexto
El CTO pidió que Claude generara el snapshot directamente. El contenedor de Claude no tiene `az login` ni debe
recibir credenciales en texto plano.

## Decisión
- `scripts/collect.py --auth proxy`: el script envía un valor de relleno y el proxy de red del entorno cloud
  ("Synapptica") inyecta el token de ARM guardado como *network secret* para `management.azure.com`.
- El token es de acceso de usuario y de corta duración (≈ 60–90 min), generado en Cloud Shell con
  `az account get-access-token --resource https://management.azure.com`. Vence solo.
- Se habilitó `prices.azure.com` (API pública, sin credenciales) en el entorno para usar precios oficiales.

## Consecuencias
- (+) Ninguna credencial queda en el repo ni en el chat, y el token expira solo.
- (−) Para cada snapshot hay que generar un token nuevo. Si se automatiza mensualmente, conviene un service
  principal de solo lectura con secreto o certificado gestionado fuera del repo.
