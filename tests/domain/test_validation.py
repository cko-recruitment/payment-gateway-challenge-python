from datetime import date

import pytest

from payment_gateway_api.domain.validation import is_card_expired

TODAY = date(2026, 12, 12)


@pytest.mark.parametrize(
    ("expiry_month", "expiry_year", "expired"),
    [
        (12, 2026, False),  # current month: still valid
        (11, 2026, True),  # previous month
        (1, 2027, False),  # next month, across the new year
        (12, 2025, True),  # same month, previous year
        (1, 2026, True),  # earlier in the current year
        (6, 2030, False),  # far in the future
    ],
)
def test_is_card_expired(expiry_month: int, expiry_year: int, expired: bool) -> None:
    result = is_card_expired(expiry_month=expiry_month, expiry_year=expiry_year, today=TODAY)

    assert result is expired


def test_card_expiring_in_december_is_expired_on_january_first() -> None:
    assert is_card_expired(expiry_month=12, expiry_year=2026, today=date(2027, 1, 1))


def test_card_is_valid_on_the_last_day_of_its_expiry_month() -> None:
    assert not is_card_expired(expiry_month=12, expiry_year=2026, today=date(2026, 12, 31))


@pytest.mark.parametrize("expiry_month", [0, 13, -1])
def test_invalid_expiry_month_raises(expiry_month: int) -> None:
    with pytest.raises(ValueError, match="between 1 and 12"):
        is_card_expired(expiry_month=expiry_month, expiry_year=2030, today=TODAY)
