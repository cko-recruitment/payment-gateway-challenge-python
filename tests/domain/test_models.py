import dataclasses
from typing import Any
from uuid import uuid4

import pytest

from payment_gateway_api.domain.models import (
    CARD_LAST_FOUR_LENGTH,
    Currency,
    Payment,
    PaymentStatus,
)


def make_payment(**overrides: Any) -> Payment:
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


def test_status_values_are_the_api_strings() -> None:
    assert str(PaymentStatus.AUTHORIZED) == "Authorized"
    assert str(PaymentStatus.DECLINED) == "Declined"


def test_payment_is_immutable() -> None:
    payment = make_payment()

    with pytest.raises(dataclasses.FrozenInstanceError):
        payment.amount = 1  # type: ignore[misc]


def test_payment_never_holds_full_card_number_or_cvv() -> None:
    field_names = {field.name for field in dataclasses.fields(Payment)}

    assert field_names.isdisjoint({"card_number", "cvv"})


@pytest.mark.parametrize("last_four", ["887", "88770", "88a7", ""])
def test_card_last_four_must_be_four_digits(last_four: str) -> None:
    with pytest.raises(ValueError, match=f"{CARD_LAST_FOUR_LENGTH} digits"):
        make_payment(card_last_four=last_four)


def test_authorized_payment_requires_authorization_code() -> None:
    with pytest.raises(ValueError, match="requires an authorization code"):
        make_payment(status=PaymentStatus.AUTHORIZED, authorization_code=None)


def test_declined_payment_has_no_authorization_code() -> None:
    with pytest.raises(ValueError, match="has no authorization code"):
        make_payment(status=PaymentStatus.DECLINED, authorization_code="abc")


def test_declined_payment_without_code_is_valid() -> None:
    payment = make_payment(status=PaymentStatus.DECLINED, authorization_code=None)

    assert payment.status is PaymentStatus.DECLINED
