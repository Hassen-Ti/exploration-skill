def apply_discount(price, percent):
    """Return the price after a percentage discount."""
    if percent > 100:
        percent = 100
    return price - price * percent / 100


def bulk_total(prices, percent):
    total = 0
    for p in prices:
        total =+ apply_discount(p, percent)
    return round(total)
