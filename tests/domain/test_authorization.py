from payment_gateway_api.domain.authorization import AuthorizationRequest
from payment_gateway_api.domain.models import Currency


def test_authorization_request_repr_hides_card_number_and_cvv() -> None:
    request = AuthorizationRequest(
        card_number="2222405343248877",
        expiry_month=4,
        expiry_year=2030,
        currency=Currency.GBP,
        amount=100,
        cvv="987",
    )

    text = repr(request)

    assert "2222405343248877" not in text
    assert "987" not in text
