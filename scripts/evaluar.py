"""Etapa 6: evalúa el clasificador contra el set etiquetado y genera un reporte.

Uso (PowerShell):
  $env:ANTHROPIC_API_KEY = aws ssm get-parameter --name /cauto/anthropic_api_key `
      --with-decryption --query Parameter.Value --output text
  python scripts/evaluar.py

Métricas:
- Acierto exacto: veredicto == esperado.
- Acierto aceptable: veredicto dentro de los aceptables del caso (casos ambiguos).
- Estafas no detectadas (falso negativo, el error más grave): esperado "estafa" y se obtuvo "seguro".
- Riesgos marcados como seguros: esperado estafa o sospechoso y se obtuvo "seguro" fuera de los aceptables.
- Falsas alarmas: esperado "seguro" y se obtuvo "estafa".
"""

import json
import os
import statistics
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from clasificador import clasificar  # noqa: E402

MODEL = os.environ.get("MODEL", "claude-haiku-5-5")


def main() -> None:
    casos = json.loads((RAIZ / "eval" / "dataset.json").read_text(encoding="utf-8"))
    key = os.environ["ANTHROPIC_API_KEY"]
    filas = []
    for c in casos:
        r = clasificar(c["texto"], key, MODEL, reenviado=c.get("reenviado", False))
        filas.append(dict(c, obtenido=r["veredicto"], latencia_ms=r["latencia_ms"], respaldo=r["respaldo"]))
        marca = "OK " if r["veredicto"] in c["aceptables"] else "XX "
        print(f"{marca}#{c['id']:>2} {c['categoria']:<32} esperado={c['esperado']:<10} obtenido={r['veredicto']}")

    n = len(filas)
    exacto = sum(f["obtenido"] == f["esperado"] for f in filas)
    aceptable = sum(f["obtenido"] in f["aceptables"] for f in filas)
    fn_estafa = [f for f in filas if f["esperado"] == "estafa" and f["obtenido"] == "seguro"]
    riesgo_seguro = [
        f
        for f in filas
        if f["esperado"] in ("estafa", "sospechoso") and f["obtenido"] == "seguro" and "seguro" not in f["aceptables"]
    ]
    falsas_alarmas = [f for f in filas if f["esperado"] == "seguro" and f["obtenido"] == "estafa"]
    respaldos = sum(f["respaldo"] for f in filas)
    lat = [f["latencia_ms"] for f in filas]

    resumen = [
        ("Casos", f"{n}"),
        ("Acierto exacto", f"{exacto}/{n} ({exacto / n:.0%})"),
        ("Acierto aceptable", f"{aceptable}/{n} ({aceptable / n:.0%})"),
        ("Estafas no detectadas (marcadas 🟢)", f"{len(fn_estafa)}"),
        ("Riesgos marcados como seguros", f"{len(riesgo_seguro)}"),
        ("Falsas alarmas (legítimo marcado 🔴)", f"{len(falsas_alarmas)}"),
        ("Respuestas de respaldo (error de API)", f"{respaldos}"),
        ("Latencia promedio", f"{statistics.mean(lat) / 1000:.1f} s"),
        ("Latencia máxima", f"{max(lat) / 1000:.1f} s"),
    ]
    print()
    for k, v in resumen:
        print(f"{k:<40} {v}")

    ahora = datetime.now().strftime("%Y-%m-%d %H:%M")
    md = [f"# Evaluación del clasificador — {ahora}", "", f"Modelo: `{MODEL}`", "", "| Métrica | Valor |", "|---|---|"]
    md += [f"| {k} | {v} |" for k, v in resumen]
    md += ["", "| # | Categoría | Esperado | Aceptables | Obtenido | ¿OK? | Latencia |"]
    md += ["|---|---|---|---|---|---|---|"]
    for f in filas:
        ok = "✅" if f["obtenido"] in f["aceptables"] else "❌"
        md.append(
            f"| {f['id']} | {f['categoria']} | {f['esperado']} | {', '.join(f['aceptables'])} "
            f"| {f['obtenido']} | {ok} | {f['latencia_ms'] / 1000:.1f} s |"
        )
    salida = RAIZ / "eval" / f"resultados-{datetime.now():%Y%m%d-%H%M}.md"
    salida.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nReporte: {salida.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
