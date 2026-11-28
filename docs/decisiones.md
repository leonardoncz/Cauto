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
| 8 | Salida de Claude por tool use con `tool_choice` forzado | JSON siempre válido según esquema; si falla, veredicto 🟡 por defecto | Pedir JSON en texto libre y parsearlo |
| 9 | Idempotencia con escritura condicional en DynamoDB (llave = ID de mensaje de Meta) | Meta reintenta webhooks; evita responder dos veces | Sin control de duplicados |
| 10 | Procesamiento síncrono en la Lambda | Suficiente para la demo (< 10 s) | Cola SQS + Lambda consumidora (previsto para el piloto) |
| 11 | El texto del mensaje se trata como dato, no como instrucción | Mitiga prompt injection dentro de mensajes de estafa | Sin delimitación |
| 12 | Vínculo usuario→familiar como JSON en SSM (prototipo) | Simula el onboarding del Plan Familia; los números son datos personales y quedan cifrados | Vinculación por mensaje y tabla en DynamoDB (MVP) |
| 13 | La alerta al familiar no incluye el mensaje original | Minimiza datos personales; basta con las señales y la sugerencia de llamar | Reenviar el mensaje completo |
| 14 | Mensajes reenviados (`context.forwarded`) nunca se tratan como saludo | Regla determinística que no depende del modelo; corrige el caso 14 de la evaluación v1 | Confiar solo en el prompt |
| 15 | Temperatura por defecto; estabilidad medida con varias corridas de la evaluación | `temperature = 0` fue rechazado por la API (el modelo razona por defecto) | `temperature = 0` con razonamiento desactivado (no verificado) |
