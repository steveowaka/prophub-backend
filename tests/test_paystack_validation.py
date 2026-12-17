import pytest

from app.services.paystack import PaystackError, validate_transaction


def test_valid_transaction():
    data = {
        "status": "success",
        "reference": "rent-123",
        "amount": 1500000,
        "currency": "KES"
    }

    assert validate_transaction(data, "rent-123", 15000) is True


def test_wrong_reference():
    data = {
        "status": "success",
        "reference": "wrong-ref",
        "amount": 1500000,
        "currency": "KES"
    }

    with pytest.raises(PaystackError):
        validate_transaction(data, "rent-123", 15000)


def test_wrong_amount():
    data = {
        "status": "success",
        "reference": "rent-123",
        "amount": 1000000,
        "currency": "KES"
    }

    with pytest.raises(PaystackError):
        validate_transaction(data, "rent-123", 15000)


def test_wrong_currency():
    data = {
        "status": "success",
        "reference": "rent-123",
        "amount": 1500000,
        "currency": "USD"
    }

    with pytest.raises(PaystackError):
        validate_transaction(data, "rent-123", 15000)


def test_unsuccessful_payment():
    data = {
        "status": "failed",
        "reference": "rent-123",
        "amount": 1500000,
        "currency": "KES"
    }

    with pytest.raises(PaystackError):
        validate_transaction(data, "rent-123", 15000)


def test_missing_transaction_details():
    with pytest.raises(PaystackError):
        validate_transaction({}, "rent-123", 15000)
