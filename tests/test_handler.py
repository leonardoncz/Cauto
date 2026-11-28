import os

from src.handler import lambda_handler


def test_verificacion_ok():
    os.environ["VERIFY_TOKEN"] = "t"
    ev = {"requestContext": {"http": {"method": "GET"}},
          "queryStringParameters": {"hub.mode": "subscribe", "hub.verify_token": "t", "hub.challenge": "42"}}
    assert lambda_handler(ev, None) == {"statusCode": 200, "body": "42"}

def test_verificacion_token_invalido():
    os.environ["VERIFY_TOKEN"] = "t"
    ev = {"requestContext": {"http": {"method": "GET"}},
          "queryStringParameters": {"hub.mode": "subscribe", "hub.verify_token": "x"}}
    assert lambda_handler(ev, None)["statusCode"] == 403
