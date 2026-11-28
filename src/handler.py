"""Webhook de WhatsApp. Fase 3: verificación + eco."""
import json
import os


def lambda_handler(event, context):
    method = event.get("requestContext", {}).get("http", {}).get("method", "GET")
    if method == "GET":  # verificación del webhook por Meta
        q = event.get("queryStringParameters") or {}
        if q.get("hub.mode") == "subscribe" and q.get("hub.verify_token") == os.environ.get("VERIFY_TOKEN"):
            return {"statusCode": 200, "body": q.get("hub.challenge", "")}
        return {"statusCode": 403, "body": "forbidden"}
    return {"statusCode": 200, "body": json.dumps({"ok": True})}
