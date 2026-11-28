# Cauto — prototipo
Asistente antifraude por WhatsApp para adultos mayores (TI02, Planeamiento Estratégico, U. de Lima, G2).

## Estructura
- `src/` código de la Lambda (Python 3.12)
- `tests/` pruebas (pytest) y set de 20 mensajes etiquetados
- `infra/` Terraform (API Gateway, Lambda, DynamoDB, SSM)
- `docs/decisiones.md` decisiones de arquitectura

## Secretos
Nunca en el repo. Se guardan en SSM Parameter Store (`/cauto/*`).
