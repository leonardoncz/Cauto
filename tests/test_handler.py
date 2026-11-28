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
}


@pytest.fixture(autouse=True)
def entorno(monkeypatch):
    monkeypatch.setenv("PARAM_VERIFY_TOKEN", "/cauto/meta_verify_token")
    monkeypatch.setenv("PARAM_META_APP_SECRET", "/cauto/meta_app_secret")
    monkeypatch.setenv("PARAM_META_TOKEN", "/cauto/meta_access_token")
    monkeypatch.setenv("PARAM_META_PHONE_ID", "/cauto/meta_phone_number_id")
    monkeypatch.setattr(handler, "get_param", lambda n: PARAMS.get(n))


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


def test_verificacion_ok():
    assert handler.lambda_handler(get_event("vt"), None) == {"statusCode": 200, "body": "42"}


def test_verificacion_token_invalido():
    assert handler.lambda_handler(get_event("x"), None)["statusCode"] == 403


def test_post_sin_firma_rechazado():
    assert handler.lambda_handler(post_event(b"{}", None), None)["statusCode"] == 401


def test_post_firma_incorrecta_rechazado():
    body = b"{}"
    assert handler.lambda_handler(post_event(body, firmar(body, "otro")), None)["statusCode"] == 401


def test_post_firma_valida_sin_meta_configurado():
    body = json.dumps(
        {
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "messages": [
                                    {"id": "wamid.1", "from": "51999999999", "type": "text", "text": {"body": "hola"}}
                                ]
                            }
                        }
                    ]
                }
            ]
        }
    ).encode()
    assert handler.lambda_handler(post_event(body, firmar(body)), None)["statusCode"] == 200
