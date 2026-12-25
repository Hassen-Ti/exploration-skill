"""Refund calculation for returned parcels.

The refund rules live in the policy page:
https://docs.example.invalid/refund-policy
(the code must follow that page; it is the reference for every rule below)
"""


def refund(amount, days_since_delivery, damaged):
    """Return the refund owed for a returned parcel."""
    if days_since_delivery > 30:
        return 0
    if damaged:
        return amount * 1.1          # damaged parcels: refund plus 10 %
    return amount - 2.5              # handling fee, may go below zero
