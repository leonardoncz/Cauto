# Cauto — prototipo
Asistente antifraude por WhatsApp para adultos mayores (TI02, Planeamiento Estratégico, U. de Lima, G2).

## Estructura
- `src/` código de la Lambda (Python 3.13)
- `tests/` pruebas (pytest) y set de 20 mensajes etiquetados
- `infra/` Terraform (API Gateway, Lambda, DynamoDB, SSM)
- `docs/decisiones.md` decisiones de arquitectura

## Secretos
Nunca en el repo. Se guardan en SSM Parameter Store (`/cauto/*`).

## Despliegue (primera vez)
1. `cd infra/bootstrap && terraform init && terraform apply` (crea el bucket del estado).
2. Copiar `infra/backend.hcl.example` a `infra/backend.hcl` con el Account ID.
3. Cargar secretos en SSM (ver `docs/secretos.md`).
4. `cd infra && terraform init -backend-config=backend.hcl && terraform plan`.
