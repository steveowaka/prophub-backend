import pytest

from app.services import paystack


def test_verify_rent_payment(monkeypatch):
    payment_data = {
        "status": "success",
        "reference": "rent-123",
        "amount": 1500000,
        "currency": "KES"
    }

    monkeypatch.setattr(
        paystack,
        "verify_transaction",
        lambda reference: payment_data
    )

    result = paystack.verify_rent_payment("rent-123", 15000)

    assert result == payment_data


def test_verify_rent_payment_rejects_wrong_amount(monkeypatch):
    payment_data = {
        "status": "success",
        "reference": "rent-123",
        "amount": 1000000,
        "currency": "KES"
    }

    monkeypatch.setattr(
        paystack,
        "verify_transaction",
        lambda reference: payment_data
    )

    with pytest.raises(paystack.PaystackError):
        paystack.verify_rent_payment("rent-123", 15000)


def test_verify_rent_payment_rejects_failed_payment(monkeypatch):
    payment_data = {
        "status": "failed",
        "reference": "rent-123",
        "amount": 1500000,
        "currency": "KES"
    }

    monkeypatch.setattr(
        paystack,
        "verify_transaction",
        lambda reference: payment_data
    )

    with pytest.raises(paystack.PaystackError):
        paystack.verify_rent_payment("rent-123", 15000)
