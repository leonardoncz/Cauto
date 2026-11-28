# Decisiones de arquitectura

| # | Decisión | Motivo | Alternativa descartada |
|---|---|---|---|
| 1 | API Gateway + Lambda (Python 3.12) | Costo cero en reposo, despliegue simple | Contenedor en ECS/App Runner |
| 2 | DynamoDB on-demand, llave = ID de mensaje de Meta | Idempotencia ante reintentos del webhook | RDS |
| 3 | Secretos en SSM Parameter Store (SecureString) | Gratuito en tier estándar | Secrets Manager |
| 4 | Terraform con estado remoto en S3 | Reproducible y destruible tras la demo | Despliegue manual en consola |
| 5 | API key de Claude en SSM (SecureString) | Plazo de entrega; WIF requiere configurar federación saliente en IAM y reglas en Claude Console | Workload Identity Federation (sin secretos de larga duración), diferido post-entrega |
| 6 | Llamadas HTTP con biblioteca estándar (urllib), sin SDKs | Evita dependencias compiladas al empaquetar desde Windows | SDK `anthropic` empaquetado para Linux |
| 7 | Throttling en API Gateway (10 rps, ráfaga 20) | Limita costo y abuso del endpoint público | Sin límite |
