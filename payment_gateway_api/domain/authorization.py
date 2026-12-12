from dataclasses import dataclass, field

from payment_gateway_api.domain.models import Currency


@dataclass(frozen=True, slots=True, kw_only=True)
class AuthorizationRequest:
    """What the acquiring bank needs to authorize a payment.

    Carries the full card number and the CVV: it must only be sent to the
    bank, never stored or logged. Both are left out of repr() so that they
    cannot leak through logs or tracebacks.
    """

    card_number: str = field(repr=False)
    expiry_month: int
    expiry_year: int
    currency: Currency
    amount: int
    cvv: str = field(repr=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class AuthorizationResult:
    """The bank's answer: authorization_code is set if and only if authorized."""

    authorized: bool
    authorization_code: str | None
