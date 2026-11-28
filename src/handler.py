"""Webhook de WhatsApp Cloud API (etapa 4: verificación, firma, clasificación e idempotencia).

Solo usa la biblioteca estándar + boto3 (incluido en el runtime de Lambda),
así el paquete no tiene dependencias compiladas.
"""

import base64
import hashlib
import hmac
import json
import logging
import os
import time
import urllib.error
import urllib.request

from clasificador import SOLO_TEXTO, clasificar, formatear, formatear_alerta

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


def enviar_texto(to: str, texto: str) -> bool:
    token = get_param(os.environ["PARAM_META_TOKEN"])
    phone_id = get_param(os.environ["PARAM_META_PHONE_ID"])
    if not token or not phone_id:
        logger.warning("Meta no configurado; no se envía respuesta")
        return False
    payload = {"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": texto}}
    req = urllib.request.Request(
        GRAPH_URL.format(phone_id=phone_id),
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            logger.info("Respuesta enviada, status=%s", r.status)
            return True
    except urllib.error.HTTPError as e:
        # El cuerpo de error de Meta no contiene secretos: código y mensaje del problema.
        detalle = e.read().decode(errors="replace")[:500]
        logger.error("Meta rechazó el envío status=%s detalle=%s", e.code, detalle)
    except (urllib.error.URLError, TimeoutError) as e:
        logger.error("No se pudo contactar a Meta: %s", type(e).__name__)
    return False


def familiar_de(numero: str) -> str | None:
    """Vínculo usuario → familiar (prototipo: JSON en SSM; en el MVP, tabla de vínculos)."""
    crudo = get_param(os.environ["PARAM_VINCULOS"])
    if not crudo:
        return None
    try:
        return json.loads(crudo).get(numero)
    except ValueError:
        logger.error("Parámetro de vínculos con JSON inválido")
        return None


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
        procesar(msg)

    return {"statusCode": 200, "body": "ok"}


def registrar_si_nuevo(msg_id: str) -> bool:
    """Escritura condicional: False si el mensaje ya se procesó (reintento de Meta)."""
    import boto3
    from botocore.exceptions import ClientError

    try:
        boto3.client("dynamodb").put_item(
            TableName=os.environ["TABLE_NAME"],
            Item={"message_id": {"S": msg_id}, "ttl": {"N": str(int(time.time()) + 7 * 86400)}},
            ConditionExpression="attribute_not_exists(message_id)",
        )
        return True
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise


def guardar_resultado(msg_id: str, tipo: str, resultado: dict) -> None:
    import boto3

    boto3.client("dynamodb").update_item(
        TableName=os.environ["TABLE_NAME"],
        Key={"message_id": {"S": msg_id}},
        UpdateExpression="SET tipo = :t, veredicto = :v, latencia_ms = :l, respaldo = :r, enviado = :e, alerta = :a",
        ExpressionAttributeValues={
            ":t": {"S": tipo},
            ":v": {"S": resultado.get("veredicto", "-")},
            ":l": {"N": str(resultado.get("latencia_ms", 0))},
            ":r": {"BOOL": bool(resultado.get("respaldo", False))},
            ":e": {"BOOL": bool(resultado.get("enviado", False))},
            ":a": {"BOOL": bool(resultado.get("alerta", False))},
        },
    )


def procesar(msg: dict) -> None:
    msg_id, tipo = msg.get("id", ""), msg.get("type", "")
    # No se registra el contenido del mensaje (privacidad); solo metadatos.
    logger.info("Mensaje recibido id=%s tipo=%s", msg_id, tipo)
    if not registrar_si_nuevo(msg_id):
        logger.info("Duplicado ignorado id=%s", msg_id)
        return
    if tipo != "text":
        enviar_texto(msg["from"], SOLO_TEXTO)
        guardar_resultado(msg_id, tipo, {"veredicto": "no_texto"})
        return
    api_key = get_param(os.environ["PARAM_ANTHROPIC_KEY"]) or ""
    reenviado = bool(msg.get("context", {}).get("forwarded") or msg.get("context", {}).get("frequently_forwarded"))
    resultado = clasificar(msg["text"]["body"], api_key, os.environ["MODEL"], reenviado=reenviado)
    logger.info(
        "Veredicto id=%s veredicto=%s latencia_ms=%s respaldo=%s",
        msg_id,
        resultado["veredicto"],
        resultado["latencia_ms"],
        resultado["respaldo"],
    )
    enviado = enviar_texto(msg["from"], formatear(resultado))
    alerta = False
    if resultado["veredicto"] == "estafa":
        familiar = familiar_de(msg["from"])
        if familiar:
            alerta = enviar_texto(familiar, formatear_alerta(msg["from"], resultado))
            logger.info("Alerta al familiar id=%s enviada=%s", msg_id, alerta)
        else:
            logger.info("Sin familiar vinculado id=%s", msg_id)
    guardar_resultado(msg_id, tipo, dict(resultado, enviado=enviado, alerta=alerta))
