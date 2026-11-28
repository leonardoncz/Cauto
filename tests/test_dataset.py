import json
from pathlib import Path

VALIDOS = {"estafa", "sospechoso", "seguro"}


def test_dataset_bien_formado():
    casos = json.loads((Path(__file__).parent.parent / "eval" / "dataset.json").read_text(encoding="utf-8"))
    assert len(casos) == 20
    assert len({c["id"] for c in casos}) == 20
    for c in casos:
        assert c["esperado"] in VALIDOS
        assert c["esperado"] in c["aceptables"]
        assert set(c["aceptables"]) <= VALIDOS
        assert c["texto"].strip()
