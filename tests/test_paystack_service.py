import pytest

from app.services import paystack
from app.services.paystack import (
    PaystackError,
    initialize_transaction,
    verify_transaction,
)


class FakeResponse:
    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self.data


def test_initialize_transaction_sends_correct_kes_amount(monkeypatch):
    monkeypatch.setenv("PAYSTACK_SECRET_KEY", "sk_test_example")

    captured = {}

    def fake_post(url, json, headers, timeout):
        captured["url"] = url
        captured["json"] = json
        captured["headers"] = headers
        captured["timeout"] = timeout

        return FakeResponse({
            "status": True,
            "data": {
                "authorization_url": "https://checkout.example.com",
                "access_code": "test_access",
                "reference": "rent_test_123",
            },
        })

    monkeypatch.setattr(paystack.requests, "post", fake_post)

    result = initialize_transaction(
        email="tenant@example.com",
        amount_kes=15000,
        reference="rent_test_123",
    )

    assert captured["url"].endswith("/transaction/initialize")
    assert captured["json"]["amount"] == 1500000
    assert captured["json"]["currency"] == "KES"
    assert captured["json"]["email"] == "tenant@example.com"
    assert captured["json"]["reference"] == "rent_test_123"
    assert captured["headers"]["Authorization"] == "Bearer sk_test_example"
    assert result["reference"] == "rent_test_123"


def test_verify_transaction_calls_paystack(monkeypatch):
    monkeypatch.setenv("PAYSTACK_SECRET_KEY", "sk_test_example")

    captured = {}

    def fake_get(url, headers, timeout):
        captured["url"] = url
        captured["headers"] = headers

        return FakeResponse({
            "status": True,
            "data": {
                "status": "success",
                "reference": "rent_test_123",
                "amount": 1500000,
                "currency": "KES",
            },
        })

    monkeypatch.setattr(paystack.requests, "get", fake_get)

    result = verify_transaction("rent_test_123")

    assert captured["url"].endswith("/transaction/verify/rent_test_123")
    assert captured["headers"]["Authorization"] == "Bearer sk_test_example"
    assert result["status"] == "success"
    assert result["amount"] == 1500000


def test_missing_secret_key_raises_error(monkeypatch):
    monkeypatch.delenv("PAYSTACK_SECRET_KEY", raising=False)

    with pytest.raises(PaystackError, match="PAYSTACK_SECRET_KEY"):
        initialize_transaction(
            "tenant@example.com",
            15000,
            "rent_test_123",
        )


@pytest.mark.parametrize("amount", [0, -100, 1.5, True])
def test_invalid_amount_is_rejected(amount):
    with pytest.raises(ValueError):
        initialize_transaction(
            "tenant@example.com",
            amount,
            "rent_test_123",
        )


def test_empty_email_is_rejected():
    with pytest.raises(ValueError):
        initialize_transaction(
            "",
            15000,
            "rent_test_123",
        )


def test_unsuccessful_initialization_raises_error(monkeypatch):
    monkeypatch.setenv("PAYSTACK_SECRET_KEY", "sk_test_example")

    def fake_post(url, json, headers, timeout):
        return FakeResponse({
            "status": False,
            "message": "Could not initialize transaction",
        })

    monkeypatch.setattr(paystack.requests, "post", fake_post)

    with pytest.raises(PaystackError):
        initialize_transaction(
            "tenant@example.com",
            15000,
            "rent_test_123",
        )


def test_unsuccessful_verification_raises_error(monkeypatch):
    monkeypatch.setenv("PAYSTACK_SECRET_KEY", "sk_test_example")

    def fake_get(url, headers, timeout):
        return FakeResponse({
            "status": False,
            "message": "Transaction reference not found",
        })

    monkeypatch.setattr(paystack.requests, "get", fake_get)

    with pytest.raises(PaystackError):
        verify_transaction("invalid_reference")
