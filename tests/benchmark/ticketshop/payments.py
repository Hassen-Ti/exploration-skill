"""Thin client of the payment provider."""
import json
import logging
import urllib.request

API = "https://pay.example.invalid/v1"
log = logging.getLogger("payments")


def _post(path, body):
    request = urllib.request.Request(API + path, json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=10) as answer:
        return json.loads(answer.read())


def charge(card, amount):
    log.info("charging %s for card %s", amount, card)
    answer = _post("/charges", {"card": card, "amount": amount})
    return answer.get("id")


def refund(payment_id, amount):
    log.info("refunding %s on %s", amount, payment_id)
    return _post("/refunds", {"payment": payment_id, "amount": amount})
