"""Buying and refunding tickets. Dates are stored in UTC, ISO format."""
from datetime import datetime

import db
import payments


def price_of(event, quantity, promo_codes):
    total = event["price"] * quantity
    for code in promo_codes:
        promo = db.one("SELECT * FROM promos WHERE code = ?", (code,))
        if promo and promo["uses"] <= promo["max_uses"]:
            total -= event["price"] * quantity * promo["percent"] / 100
            db.execute("UPDATE promos SET uses = uses + 1 WHERE code = ?", (code,))
    return total


def buy(user, event_id, quantity, card, promo_codes=()):
    event = db.one("SELECT * FROM events WHERE id = ?", (event_id,))
    if event is None:
        return {"error": "Unknown event"}
    if datetime.now().isoformat() > event["sale_closes"]:
        return {"error": "Sales are closed"}
    if event["sold"] + quantity > event["capacity"]:
        return {"error": "Sold out"}
    total = price_of(event, quantity, promo_codes)
    payment_id = payments.charge(card, total)
    order_id = db.execute(
        "INSERT INTO orders (user_id, event_id, quantity, total, status, payment_id, created_at) "
        "VALUES (?, ?, ?, ?, 'paid', ?, ?)",
        (user["id"], event_id, quantity, total, payment_id, datetime.utcnow().isoformat()))
    db.execute("UPDATE events SET sold = ? WHERE id = ?", (event["sold"] + quantity, event_id))
    return {"order_id": order_id, "total": total}


def refund(order_id):
    order = db.one("SELECT * FROM orders WHERE id = ?", (order_id,))
    if order is None:
        return {"error": "Unknown order"}
    payments.refund(order["payment_id"], order["total"])
    db.execute("UPDATE orders SET status = 'refunded' WHERE id = ?", (order_id,))
    return {"refunded": order["total"]}
