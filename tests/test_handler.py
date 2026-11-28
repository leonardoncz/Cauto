import hashlib
import hmac
import json

import pytest

from src import handler

PARAMS = {
    "/cauto/meta_verify_token": "vt",
    "/cauto/meta_app_secret": "secreto",
    "/cauto/meta_access_token": None,
    "/cauto/meta_phone_number_id": None,
    "/cauto/anthropic_api_key": "k",
    "/cauto/vinculos": '{"51999999999": "51988888888"}',
}


@pytest.fixture(autouse=True)
def entorno(monkeypatch):
    monkeypatch.setenv("PARAM_VERIFY_TOKEN", "/cauto/meta_verify_token")
    monkeypatch.setenv("PARAM_META_APP_SECRET", "/cauto/meta_app_secret")
    monkeypatch.setenv("PARAM_META_TOKEN", "/cauto/meta_access_token")
    monkeypatch.setenv("PARAM_META_PHONE_ID", "/cauto/meta_phone_number_id")
    monkeypatch.setenv("PARAM_ANTHROPIC_KEY", "/cauto/anthropic_api_key")
    monkeypatch.setenv("PARAM_VINCULOS", "/cauto/vinculos")
    monkeypatch.setenv("MODEL", "claude-haiku-5-5")
    monkeypatch.setenv("TABLE_NAME", "t")
    monkeypatch.setattr(handler, "get_param", lambda n: PARAMS.get(n))


@pytest.fixture
def espias(monkeypatch):
    enviados, vistos, guardados = [], set(), []

    def registrar(msg_id):
        if msg_id in vistos:
            return False
        vistos.add(msg_id)
        return True

    monkeypatch.setattr(handler, "registrar_si_nuevo", registrar)
    monkeypatch.setattr(handler, "guardar_resultado", lambda *a: guardados.append(a))
    monkeypatch.setattr(handler, "enviar_texto", lambda to, txt: enviados.append((to, txt)) or True)
    monkeypatch.setattr(
        handler,
        "clasificar",
        lambda texto, key, model, reenviado=False: {
            "veredicto": "estafa",
            "motivo": "Pide dinero urgente.",
            "accion": "No pague.",
            "latencia_ms": 5,
            "respaldo": False,
        },
    )
    return enviados, guardados


def get_event(token):
    return {
        "requestContext": {"http": {"method": "GET"}},
        "queryStringParameters": {"hub.mode": "subscribe", "hub.verify_token": token, "hub.challenge": "42"},
    }


def post_event(body: bytes, firma: str | None):
    headers = {"X-Hub-Signature-256": firma} if firma else {}
    return {"requestContext": {"http": {"method": "POST"}}, "body": body.decode(), "headers": headers}


def firmar(body: bytes, secret="secreto"):
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def webhook(mensaje: dict) -> bytes:
    return json.dumps({"entry": [{"changes": [{"value": {"messages": [mensaje]}}]}]}).encode()


TEXTO = {"id": "wamid.1", "from": "51999999999", "type": "text", "text": {"body": "hola mamá cambié de número"}}


def test_verificacion_ok():
    assert handler.lambda_handler(get_event("vt"), None) == {"statusCode": 200, "body": "42"}


def test_verificacion_token_invalido():
    assert handler.lambda_handler(get_event("x"), None)["statusCode"] == 403


def test_post_sin_firma_rechazado():
    assert handler.lambda_handler(post_event(b"{}", None), None)["statusCode"] == 401


def test_post_firma_incorrecta_rechazado():
    body = b"{}"
    assert handler.lambda_handler(post_event(body, firmar(body, "otro")), None)["statusCode"] == 401


def test_texto_recibe_veredicto(espias):
    enviados, guardados = espias
    body = webhook(TEXTO)
    assert handler.lambda_handler(post_event(body, firmar(body)), None)["statusCode"] == 200
    assert enviados[0][0] == "51999999999" and enviados[0][1].startswith("🔴")
    assert guardados[0][2]["veredicto"] == "estafa"


def test_estafa_alerta_al_familiar(espias):
    enviados, guardados = espias
    body = webhook(TEXTO)
    handler.lambda_handler(post_event(body, firmar(body)), None)
    assert len(enviados) == 2
    assert enviados[1][0] == "51988888888" and "terminado en 999" in enviados[1][1]
    assert "hola mamá" not in enviados[1][1]  # no reenvía el mensaje original
    assert guardados[0][2]["alerta"] is True


def test_sin_vinculo_no_alerta(espias, monkeypatch):
    enviados, guardados = espias
    monkeypatch.setitem(PARAMS, "/cauto/vinculos", None)
    body = webhook(TEXTO)
    handler.lambda_handler(post_event(body, firmar(body)), None)
    assert len(enviados) == 1 and guardados[0][2]["alerta"] is False


def test_reintento_de_meta_no_responde_dos_veces(espias):
    enviados, _ = espias
    body = webhook(TEXTO)
    handler.lambda_handler(post_event(body, firmar(body)), None)
    handler.lambda_handler(post_event(body, firmar(body)), None)
    assert len(enviados) == 2  # respuesta + alerta, una sola vez


def test_no_texto_pide_copiar(espias):
    enviados, _ = espias
    body = webhook({"id": "wamid.2", "from": "51999999999", "type": "image", "image": {}})
    handler.lambda_handler(post_event(body, firmar(body)), None)
    assert "solo puedo revisar mensajes de texto" in enviados[0][1]


def test_estados_de_entrega_se_ignoran(espias):
    enviados, _ = espias
    body = json.dumps({"entry": [{"changes": [{"value": {"statuses": [{"status": "read"}]}}]}]}).encode()
    assert handler.lambda_handler(post_event(body, firmar(body)), None)["statusCode"] == 200
    assert enviados == []
