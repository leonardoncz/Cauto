"""Webhook de WhatsApp Cloud API (etapa 3: verificación, firma y eco).

Solo usa la biblioteca estándar + boto3 (incluido en el runtime de Lambda),
así el paquete no tiene dependencias compiladas.
"""

import base64
import hashlib
import hmac
import json
import logging
import os
import urllib.request

logger = logging.getLogger()
logger.setLevel(logging.INFO)

GRAPH_URL = "https://graph.facebook.com/v23.0/{phone_id}/messages"
_cache: dict[str, str | None] = {}


def get_param(name: str) -> str | None:
    """Lee un parámetro SecureString de SSM y lo cachea por contenedor.

    Si el parámetro aún no existe (p. ej., Meta pendiente) devuelve None y no lo
    cachea, para que se lea en cuanto se cargue.
    """
    if _cache.get(name) is None:
        import boto3
        from botocore.exceptions import ClientError

        try:
            resp = boto3.client("ssm").get_parameter(Name=name, WithDecryption=True)
            _cache[name] = resp["Parameter"]["Value"]
        except ClientError:
            logger.warning("Parámetro no disponible: %s", name)
            return None
    return _cache[name]


def firma_valida(body: bytes, header: str | None, secret: str | None) -> bool:
    if not header or not secret or not header.startswith("sha256="):
        return False
    esperado = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperado, header.removeprefix("sha256="))


def enviar_texto(to: str, texto: str) -> None:
    token = get_param(os.environ["PARAM_META_TOKEN"])
    phone_id = get_param(os.environ["PARAM_META_PHONE_ID"])
    if not token or not phone_id:
        logger.warning("Meta no configurado; no se envía respuesta")
        return
    payload = {"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": texto}}
    req = urllib.request.Request(
        GRAPH_URL.format(phone_id=phone_id),
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=8) as r:
        logger.info("Respuesta enviada, status=%s", r.status)


def extraer_mensajes(data: dict) -> list[dict]:
    mensajes = []
    for entry in data.get("entry", []):
        for change in entry.get("changes", []):
            mensajes.extend(change.get("value", {}).get("messages", []))
    return mensajes


def lambda_handler(event, context):
    method = event.get("requestContext", {}).get("http", {}).get("method", "GET")

    if method == "GET":  # verificación del webhook por Meta
        q = event.get("queryStringParameters") or {}
        token = get_param(os.environ["PARAM_VERIFY_TOKEN"])
        if q.get("hub.mode") == "subscribe" and token and q.get("hub.verify_token") == token:
            return {"statusCode": 200, "body": q.get("hub.challenge", "")}
        return {"statusCode": 403, "body": "forbidden"}

    raw = event.get("body") or ""
    body = base64.b64decode(raw) if event.get("isBase64Encoded") else raw.encode()
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    secret = get_param(os.environ["PARAM_META_APP_SECRET"])
    if not firma_valida(body, headers.get("x-hub-signature-256"), secret):
        logger.warning("Firma inválida o app secret no configurado")
        return {"statusCode": 401, "body": "invalid signature"}

    for msg in extraer_mensajes(json.loads(body)):
        # No se registra el contenido del mensaje (privacidad); solo metadatos.
        logger.info("Mensaje recibido id=%s tipo=%s", msg.get("id"), msg.get("type"))
        if msg.get("type") == "text":
            enviar_texto(msg["from"], f"Eco: {msg['text']['body']}")

    return {"statusCode": 200, "body": "ok"}
