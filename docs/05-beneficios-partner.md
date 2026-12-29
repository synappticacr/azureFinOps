# Beneficios de partner de Microsoft (Partner Center, 2026-12-29)

Fuente: captura de Partner Center compartida por el CTO (Benefits → Overview). Responde en parte a **P6**.

## Inventario

| Beneficio | Cantidad | Vence | ¿Sirve para Azure? |
|---|---|---|---|
| **Crédito de Azure** – FAM Build & Publish Premium | **30,000 USD** | 4 nov (año por confirmar) | **Sí**, es el beneficio de mayor impacto |
| **Visual Studio Enterprise** (suscripción activa) | **18 licencias sin asignar** | — | Sí: crédito mensual de Azure para desarrollo y pruebas, y acceso a precios Dev/Test |
| Dynamics 365 Sales / Field Service / Customer Service Partner Sandbox | 25 licencias | 4 nov | No |
| Microsoft Dragon Copilot por usuario | 40 licencias | 4 nov | No |

**El crédito aún no se ha canjeado:** las 5 suscripciones actuales son Pay-As-You-Go, sin límite de gasto
(`meta/suscripciones.json`). Al canjearlo, el crédito queda asociado a una suscripción concreta y solo
cubre el consumo de esa suscripción, no el de las suscripciones Pay-As-You-Go existentes.

## Qué hay que confirmar antes de canjear (en los términos del beneficio en Partner Center)

1. **Qué significa "4 nov":** si es la fecha límite para canjear (y el crédito dura 12 meses desde el canje)
   o la fecha en que vence el crédito. Cambia cuánto se puede aprovechar.
2. **Uso permitido:** si el crédito puede pagar **cargas de producción de clientes** (Qmatic BCR, Voz en
   Acción) o solo desarrollo, pruebas, demos y la solución propia de Synapptica.
3. **Qué no cubre:** normalmente Marketplace de terceros, planes de soporte, reservas y savings plans.
4. **Tipo de suscripción** que crea el canje y si admite mover recursos desde las suscripciones actuales.

## Cuánto se puede aprovechar

| Escenario | Qué se mueve a la suscripción con crédito | USD/mes que cubre | Consumo hasta el 4 nov 2027 (≈ 10 meses) |
|---|---|---|---|
| **A. Seguro** | Synapptica interna (`vm-synapptica-prod`), QA Orchestra, portal, prueba de carga de Punto País y las segundas instancias de alta disponibilidad (A-43/A-45) | ≈ 600 + lo nuevo | ≈ 6,000–8,000 |
| **B. Si los términos permiten producción de clientes** | Todo, incluido Qmatic BCR y Voz en Acción | ≈ 1,420 (ya optimizado) | ≈ 14,200 |

Aun moviendo todo, el crédito no se consume completo antes del 4 nov 2027 si esa es la fecha de vencimiento.
Si el crédito dura 12 meses desde el canje, conviene canjearlo **justo antes** de mover las cargas.

**Importante:** el crédito reduce el **gasto en efectivo** mientras dura, pero no es un ahorro estructural.
El plan de optimización sigue igual de válido: al vencer el crédito se vuelve a pagar el costo real.

## Efecto en el plan

- **Savings Plan (A-30) y reserva de PostgreSQL (A-36):** no se compran para cargas que paga el crédito.
  Si BCR pasa a la suscripción con crédito, se posponen hasta que el crédito se agote.
- **Backup (A-02):** el backup de las VMs se configuró el 2026-12-29 en `Synapptica-Qmatic`. Mover una VM
  protegida a otra suscripción exige detener la protección (conservando los datos) y volver a protegerla
  en un vault de la suscripción nueva.
- **Mover recursos:** antes de mover hay que validar con la API de validación de movimiento qué tipos lo
  admiten (Front Door, ACS, Container Apps, IPs públicas, NAT Gateway) y planificar ventana.
- **Prueba de carga de Punto País (A-41):** el ambiente espejo y las horas de prueba son el uso ideal del crédito.

## Visual Studio Enterprise: 18 licencias sin usar

- **Asignarlas a los desarrolladores:** cada suscriptor recibe un crédito mensual de Azure para desarrollo y
  pruebas individuales (el monto se ve al activarlo en my.visualstudio.com) y las herramientas de Visual Studio.
- **Precios Dev/Test:** con suscriptores activos se puede crear una suscripción **Pay-As-You-Go Dev/Test**
  para QA. Ahí las VMs Windows no pagan la licencia de Windows y otros servicios tienen descuento. Encaja con
  QA Orchestra (`vm-orchestra`, `vm-ticket-mobile`, Windows) y con la acción A-32 del plan.
- Ese crédito y esa suscripción son **solo para desarrollo y pruebas**, nunca para producción.
