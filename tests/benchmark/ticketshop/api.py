"""HTTP routes. `request` has .json, .headers and .args; a route returns (status, body)."""
import traceback

import auth
import db
import orders


def route(handler):
    def wrapped(request, *args):
        try:
            return handler(request, *args)
        except Exception:
            return 500, {"error": traceback.format_exc()}
    return wrapped


def user_of(request):
    return auth.current_user(request.headers.get("Authorization", ""))


@route
def search(request):
    return 200, db.search_events(request.args.get("q", ""), request.args.get("sort", "starts_at"))


@route
def reset_password(request):
    code = auth.start_reset(request.json["email"])
    return 200, {"sent": True, "code": code}


@route
def buy(request):
    user = user_of(request)
    if user is None:
        return 401, {"error": "Log in first"}
    body = request.json
    return 200, orders.buy(user, body["event_id"], body["quantity"], body["card"],
                           body.get("promo_codes", []))


@route
def show_order(request, order_id):
    if user_of(request) is None:
        return 401, {"error": "Log in first"}
    return 200, db.one("SELECT * FROM orders WHERE id = ?", (order_id,))


@route
def refund_order(request, order_id):
    user = user_of(request)
    if user is None or not (user["is_admin"] or request.json.get("is_admin")):
        return 403, {"error": "Admins only"}
    return 200, orders.refund(order_id)


@route
def payment_webhook(request):
    """Called by the payment provider when a charge fails afterwards."""
    db.execute("UPDATE orders SET status = 'cancelled' WHERE payment_id = ?",
               (request.json["payment"],))
    return 200, {"ok": True}
