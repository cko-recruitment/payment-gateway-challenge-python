from datetime import date


def is_card_expired(*, expiry_month: int, expiry_year: int, today: date) -> bool:
    """Tell whether the card has expired on `today`.

    A card stays valid until the end of its expiry month, so a card expiring
    this month is not expired yet.
    """
    if not 1 <= expiry_month <= 12:
        raise ValueError("expiry_month must be between 1 and 12")
    # Tuples compare element by element: the year first, then the month.
    return (expiry_year, expiry_month) < (today.year, today.month)
