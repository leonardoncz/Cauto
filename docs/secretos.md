# Secretos (SSM Parameter Store, SecureString)

Se cargan con la CLI, nunca con Terraform ni en el repo.

| Parámetro | Contenido | Estado |
|---|---|---|
| `/cauto/anthropic_api_key` | API key de Claude | Etapa 0 |
| `/cauto/meta_access_token` | Token de System User de Meta | Cuando Meta esté listo |
| `/cauto/meta_app_secret` | App secret (firma del webhook) | Cuando Meta esté listo |
| `/cauto/meta_verify_token` | Token propio para la verificación GET | Etapa 3 |
| `/cauto/meta_phone_number_id` | Phone number ID (no es secreto, se guarda junto al resto) | Cuando Meta esté listo |
| `/cauto/vinculos` | JSON `{"<número usuario>": "<número familiar>"}` (datos personales) | Etapa 5 |
| `/cauto/webrisk_api_key` | API key de Google Web Risk | Opcional |

Carga (PowerShell), sin que el valor quede en el historial:

```powershell
$v = Read-Host "valor" -MaskInput
aws ssm put-parameter --name "/cauto/anthropic_api_key" --type SecureString --value $v --overwrite
Remove-Variable v
```
