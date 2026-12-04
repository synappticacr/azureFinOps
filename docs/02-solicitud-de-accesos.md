# 02 — Solicitud de accesos

Para el análisis se necesitan **únicamente permisos de lectura**. Ninguno de los roles listados permite crear,
modificar o eliminar recursos.

## 1. Roles de Azure RBAC (obligatorios)

Asignar a la identidad que ejecutará la recolección, idealmente en el **Tenant Root Management Group**
(así hereda a todas las suscripciones actuales y futuras). Si no se usan management groups, asignar en **cada suscripción**.

| Rol (built-in) | Ámbito | Para qué |
|---|---|---|
| **Reader** | Root MG o cada suscripción | Inventario (Resource Graph), configuración, métricas de Azure Monitor, recomendaciones de Advisor |
| **Cost Management Reader** | Root MG o cada suscripción | Costos reales y amortizados, presupuestos, recomendaciones de reservas |
| **Security Reader** | Root MG o cada suscripción | Secure Score, planes y recomendaciones de Defender for Cloud |
| **Log Analytics Reader** | Workspaces (o heredado) | Volumen de ingesta por tabla (el mayor generador de costo oculto en monitoreo) |

> Si la persona que ejecuta Cloud Shell ya es **Owner** o **Contributor** en todo, no hace falta asignar nada:
> el recolector solo usa operaciones de lectura.

## 2. Facturación (muy recomendable)

Las reservas, savings plans y el costo a nivel de contrato viven **fuera** de las suscripciones. El rol depende
del tipo de contrato (lo indica el campo `quotaId` de la suscripción, o el portal en *Cost Management + Billing*):

| Tipo de contrato | Rol de lectura |
|---|---|
| **Microsoft Customer Agreement (MCA)** | *Billing account reader* o *Billing profile reader* |
| **Enterprise Agreement (EA)** | *Enterprise administrator (read only)* |
| **CSP (a través de un partner)** | El partner tiene la factura; pedirle exportación de costos y precios negociados. Dentro del tenant: *Cost Management Reader* |
| **Pay-As-You-Go (MOSP)** | Account Administrator o *Billing Reader* en la suscripción |

Además, para ver reservas y savings plans existentes: rol **Reservations Reader** (a nivel de tenant) o ser
propietario de las órdenes de compra.

## 3. Opcional — Microsoft Entra ID
**Global Reader** (o *Directory Readers*) solo si se quiere incluir revisión de identidades: service principals
con secretos expirados o sin uso, cuentas con roles privilegiados. No es necesario para la parte de costos.

## 4. ¿Quién ejecuta la recolección? (opciones)

| Opción | Cómo | Pros | Contras |
|---|---|---|---|
| **A. Cloud Shell (recomendada)** | El CTO abre `shell.azure.com` y corre `scripts/collect.py`. Sube el snapshot al repo. | Ninguna credencial sale del tenant; 5–10 min; repetible cada mes. | Requiere 10 min del CTO por snapshot. |
| **B. Equipo del CTO conectado a Claude** | Conectar una carpeta del equipo del CTO (con `az login` hecho) a la sesión de Claude Code vía Remote Control. | Claude ejecuta y analiza en vivo, iterando consultas. | Requiere Claude desktop app y Remote Control activo. |
| **C. Service principal de solo lectura** | Crear un SP con los roles de la sección 1 y habilitar `management.azure.com` en la red del entorno cloud de Claude. | Autonomía total para iterar. | Hay que gestionar un secreto/certificado y rotarlo; mayor superficie de riesgo. No recomendado para un assessment puntual. |

### Comandos para asignar roles (si hace falta)

Reemplazar `<OBJECT_ID>` por el id del usuario o grupo y `<MG_ID>` por el id del management group raíz
(normalmente igual al tenant id):

```bash
for ROLE in "Reader" "Cost Management Reader" "Security Reader" "Log Analytics Reader"; do az role assignment create --assignee-object-id <OBJECT_ID> --assignee-principal-type User --role "$ROLE" --scope "/providers/Microsoft.Management/managementGroups/<MG_ID>"; done
```

## 5. Información fuera de Azure
Ver [`03-cuestionario-cto.md`](03-cuestionario-cto.md). Además:
- Las **últimas 3–6 facturas** de Azure (PDF o CSV), sobre todo si es CSP (los precios del partner pueden
  diferir del portal).
- Si existe, la **exportación programada de costos** (idealmente formato FOCUS) a una Storage Account:
  permite análisis de más de 12 meses y es la base de la operación FinOps continua.
