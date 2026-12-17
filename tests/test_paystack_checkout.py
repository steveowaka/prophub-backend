from app.services import paystack


def test_payment_reference_is_unique():
    first = paystack.generate_payment_reference()
    second = paystack.generate_payment_reference()

    assert first.startswith("rent_")
    assert second.startswith("rent_")
    assert first != second


def test_create_rent_checkout(monkeypatch):
    def fake_initialize(email, amount_kes, reference, callback_url=None):
        assert email == "tenant@example.com"
        assert amount_kes == 15000
        assert reference.startswith("rent_")

        return {
            "authorization_url": "https://checkout.paystack.com/test",
            "access_code": "test_access"
        }

    monkeypatch.setattr(
        paystack,
        "initialize_transaction",
        fake_initialize
    )

    result = paystack.create_rent_checkout(
        "tenant@example.com",
        15000
    )

    assert result["reference"].startswith("rent_")
    assert result["authorization_url"] == "https://checkout.paystack.com/test"
    assert result["access_code"] == "test_access"
