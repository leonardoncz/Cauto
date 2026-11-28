import io
import json
import urllib.error

from src import clasificador


class Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def respuesta_claude(entrada: dict) -> Resp:
    data = {"content": [{"type": "tool_use", "name": "emitir_veredicto", "input": entrada}]}
    return Resp(json.dumps(data).encode())


def test_extrae_veredicto(monkeypatch):
    entrada = {"veredicto": "estafa", "motivo": "Pide su clave.", "accion": "No responda."}
    monkeypatch.setattr(clasificador.urllib.request, "urlopen", lambda req, timeout: respuesta_claude(entrada))
    r = clasificador.clasificar("texto", "k", "m")
    assert r["veredicto"] == "estafa" and r["respaldo"] is False


def test_veredicto_fuera_de_esquema_usa_respaldo(monkeypatch):
    entrada = {"veredicto": "quizas", "motivo": "x", "accion": "y"}
    monkeypatch.setattr(clasificador.urllib.request, "urlopen", lambda req, timeout: respuesta_claude(entrada))
    r = clasificador.clasificar("texto", "k", "m")
    assert r["veredicto"] == "sospechoso" and r["respaldo"] is True


def test_error_de_red_usa_respaldo(monkeypatch):
    def falla(req, timeout):
        raise urllib.error.URLError("caido")

    monkeypatch.setattr(clasificador.urllib.request, "urlopen", falla)
    r = clasificador.clasificar("texto", "k", "m")
    assert r["veredicto"] == "sospechoso" and r["respaldo"] is True


def test_formato_estafa():
    txt = clasificador.formatear({"veredicto": "estafa", "motivo": "M.", "accion": "A."})
    assert txt.startswith("🔴 *Muy probablemente") and "*Qué hacer:* A." in txt


def test_formato_no_aplica_es_bienvenida():
    assert "soy *Cauto*" in clasificador.formatear({"veredicto": "no_aplica", "motivo": "", "accion": ""})


def test_seguro_nunca_garantiza():
    txt = clasificador.formatear({"veredicto": "seguro", "motivo": "M.", "accion": "A."})
    assert "no puedo garantizarlo" in txt
