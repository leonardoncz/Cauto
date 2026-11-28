"""Prueba el clasificador desde la terminal, sin WhatsApp.

Uso (PowerShell):
  $env:ANTHROPIC_API_KEY = aws ssm get-parameter --name /cauto/anthropic_api_key `
      --with-decryption --query Parameter.Value --output text
  python scripts/probar.py "Hola mamá, cambié de número, yapéame 300 soles urgente"
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from clasificador import clasificar, formatear  # noqa: E402

texto = " ".join(sys.argv[1:]) or "Hola, ¿cómo estás?"
r = clasificar(texto, os.environ["ANTHROPIC_API_KEY"], os.environ.get("MODEL", "claude-haiku-5-5"))
print(f"[{r['veredicto']} | {r['latencia_ms']} ms | respaldo={r['respaldo']}]\n")
print(formatear(r))
