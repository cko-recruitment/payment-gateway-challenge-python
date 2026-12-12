from typing import Any
from uuid import uuid4

from payment_gateway_api.domain.models import Currency, Payment, PaymentStatus


def make_payment(**overrides: Any) -> Payment:
    """Return a valid Authorized payment; keyword arguments replace its fields.

    A fresh random id is generated on each call unless `id` is given.
    """
    fields: dict[str, Any] = {
        "id": uuid4(),
        "status": PaymentStatus.AUTHORIZED,
        "card_last_four": "8877",
        "expiry_month": 4,
        "expiry_year": 2030,
        "currency": Currency.GBP,
        "amount": 1050,
        "authorization_code": "0bb07405-6d44-4b50-a14f-7ae0beff13ad",
    }
    return Payment(**(fields | overrides))
