# 03 — Cuestionario para el CTO

Información que **no se puede obtener de Azure** y que cambia las recomendaciones. Responder directamente
en este archivo (debajo de cada pregunta) o en la conversación; se consolidará en `00-contexto.md`.

## A. Negocio y prioridades
1. ¿Cuál es el gasto mensual aproximado en Azure hoy y cuál sería el objetivo (monto o % de reducción)?
2. ¿Qué pesa más ahora: reducir costo, mejorar confiabilidad, seguridad/cumplimiento o velocidad de entrega?
3. ¿Crecimiento esperado en 12 meses (clientes, usuarios, nuevas cargas)? Determina si conviene comprometer
   reservas/savings plans a 1 o 3 años.
4. ¿El costo de Azure se traslada a clientes (por contrato, por proyecto)? ¿Necesitan *showback/chargeback* por cliente?

## B. Contrato y facturación
5. Tipo de contrato: EA, MCA, CSP (¿qué partner?) o Pay-As-You-Go. ¿Moneda de facturación?
6. ¿Hay descuentos negociados, créditos (p. ej. Microsoft for Startups / Founders Hub, MACC) o compromisos de consumo?
7. ¿Tienen reservas o savings plans vigentes? ¿Fechas de vencimiento?
8. ¿Cuentan con licencias Windows Server / SQL Server con Software Assurance o suscripción (habilitan Azure Hybrid Benefit)?
9. ¿Los desarrolladores tienen suscripciones Visual Studio (habilitan precios Dev/Test en suscripciones no productivas)?

## C. Cargas de trabajo
10. Listar productos/sistemas en Azure, su cliente y su criticidad. Por ejemplo: ¿qué son `voz-en-accion`,
    `bcr-citas-web`, `counterCajaAnde`, `orchestra-counter` y dónde corren?
11. Ambientes por producto (prod / QA / dev / demo). ¿Los no productivos deben estar encendidos 24×7?
12. Horario real de uso de cada sistema (p. ej. horario bancario de lunes a sábado) → oportunidad de
    apagado programado o escalado por horario.
13. SLA / RTO / RPO comprometidos con cada cliente.
14. ¿Hay cargas que no deban tocarse (congeladas por contrato, auditoría o fin de vida)?

## D. Cumplimiento y regiones
15. ¿Algún cliente exige residencia de datos, región específica o certificaciones? (Relevante para clientes
    del sector financiero; condiciona mover cargas a regiones más baratas.)
16. ¿Hay auditorías periódicas que requieran retención de logs/backups por un período mínimo?

## E. Operación
17. ¿Cómo se despliega la infraestructura: IaC (Bicep/Terraform), pipelines (GitHub Actions / Azure DevOps) o portal?
18. ¿Quién opera Azure (equipo interno, proveedor)? ¿Quién aprueba la creación de recursos?
19. ¿Herramientas de monitoreo además de Azure Monitor (p. ej. Datadog)? Duplicar ingesta de logs es un costo común.
20. ¿Hay una convención de nombres y etiquetas? ¿Qué etiquetas les servirían (cliente, producto, ambiente, dueño, centro de costo)?

## F. Puntos de dolor conocidos
21. ¿Qué servicio o factura los sorprendió últimamente?
22. ¿Incidentes recientes de disponibilidad o rendimiento?
23. ¿Recursos que saben que "sobran" pero nadie se anima a borrar?
