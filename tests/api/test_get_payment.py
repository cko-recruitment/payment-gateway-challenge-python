from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from payment_gateway_api.api.errors import PAYMENT_NOT_FOUND_MESSAGE
from payment_gateway_api.app import create_app
from tests.api.test_payments import VALID_BODY
from tests.fakes import FakeBank


def test_get_returns_the_processed_payment(client: TestClient) -> None:
    created = client.post("/payments", json=VALID_BODY).json()

    response = client.get(f"/payments/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_get_never_returns_card_number_or_cvv(client: TestClient) -> None:
    created = client.post("/payments", json=VALID_BODY).json()

    text = client.get(f"/payments/{created['id']}").text

    assert VALID_BODY["card_number"] not in text
    assert '"cvv"' not in text


@pytest.mark.parametrize(
    "payment_id",
    [
        str(uuid4()),  # well formed, unknown
        "abc",  # malformed
        "pay_f2ws3hn4ijquzbytp3v5lsfxge",  # Checkout's format, not ours
    ],
)
def test_unknown_or_malformed_id_returns_404(client: TestClient, payment_id: str) -> None:
    response = client.get(f"/payments/{payment_id}")

    assert response.status_code == 404
    assert response.json() == {"message": PAYMENT_NOT_FOUND_MESSAGE}


def test_payments_are_not_shared_between_apps(client: TestClient) -> None:
    created = client.post("/payments", json=VALID_BODY).json()

    with TestClient(create_app(bank=FakeBank())) as other_client:
        assert other_client.get(f"/payments/{created['id']}").status_code == 404
