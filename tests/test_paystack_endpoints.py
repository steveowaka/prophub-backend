from datetime import date

import pytest

from app.models import (
    User,
    Property,
    Unit,
    Tenant,
    Payment,
    PaystackCheckout,
)
from app.security import create_access_token, hash_password
from app.services import paystack


def create_test_tenant(db):
    landlord = User(
        full_name="Test Landlord",
        email="landlord-paystack@example.com",
        hashed_password=hash_password("password123"),
        role="landlord"
    )

    tenant_user = User(
        full_name="Test Tenant",
        email="tenant-paystack@example.com",
        hashed_password=hash_password("password123"),
        role="tenant"
    )

    db.add_all([landlord, tenant_user])
    db.commit()
    db.refresh(landlord)
    db.refresh(tenant_user)

    property = Property(
        name="Test Property",
        location="Nairobi",
        owner_id=landlord.id
    )

    db.add(property)
    db.commit()
    db.refresh(property)

    unit = Unit(
        unit_number="A1",
        monthly_rent=15000,
        property_id=property.id
    )

    db.add(unit)
    db.commit()
    db.refresh(unit)

    tenant = Tenant(
        full_name="Test Tenant",
        phone="0712345678",
        id_number="12345678",
        email="tenant-paystack@example.com",
        move_in_date=date.today(),
        unit_id=unit.id
    )

    db.add(tenant)
    db.commit()
    db.refresh(tenant)

    token = create_access_token(tenant_user.id)

    return tenant, {
        "Authorization": f"Bearer {token}"
    }


def test_tenant_can_create_paystack_checkout(
    client, db_session, monkeypatch
):
    tenant, headers = create_test_tenant(db_session)

    def fake_checkout(email, amount_kes):
        assert email == tenant.email
        assert amount_kes == 15000

        return {
            "reference": "rent_test_checkout",
            "authorization_url": "https://checkout.paystack.com/test",
            "access_code": "test_access"
        }

    monkeypatch.setattr(
        paystack,
        "create_rent_checkout",
        fake_checkout
    )

    response = client.post(
        "/payments/paystack/checkout",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["amount"] == 15000
    assert response.json()["reference"] == "rent_test_checkout"

    saved_checkout = db_session.query(PaystackCheckout).first()

    assert saved_checkout is not None
    assert saved_checkout.tenant_id == tenant.id


def test_tenant_can_verify_and_save_payment(
    client, db_session, monkeypatch
):
    tenant, headers = create_test_tenant(db_session)

    checkout = PaystackCheckout(
        reference="rent_test_verify",
        amount=15000,
        month_paid_for=date.today().strftime("%Y-%m"),
        tenant_id=tenant.id
    )

    db_session.add(checkout)
    db_session.commit()

    def fake_verify(reference, amount_kes):
        assert reference == "rent_test_verify"
        assert amount_kes == 15000

        return {
            "status": "success",
            "reference": reference,
            "amount": 1500000,
            "currency": "KES"
        }

    monkeypatch.setattr(
        paystack,
        "verify_rent_payment",
        fake_verify
    )

    response = client.post(
        "/payments/paystack/verify",
        headers=headers,
        json={"reference": "rent_test_verify"}
    )

    assert response.status_code == 200
    assert response.json()["method"] == "Paystack"
    assert response.json()["amount"] == 15000
    assert response.json()["paystack_reference"] == "rent_test_verify"

    saved_payment = db_session.query(Payment).first()

    assert saved_payment is not None
    assert saved_payment.tenant_id == tenant.id

    # The pending checkout should be deleted after successful payment.
    assert db_session.query(PaystackCheckout).count() == 0


def test_tenant_cannot_verify_another_tenants_checkout(
    client, db_session, monkeypatch
):
    tenant, headers = create_test_tenant(db_session)

    checkout = PaystackCheckout(
        reference="another_tenant_reference",
        amount=15000,
        month_paid_for=date.today().strftime("%Y-%m"),
        tenant_id=999
    )

    db_session.add(checkout)
    db_session.commit()

    def should_not_run(reference, amount_kes):
        pytest.fail("Paystack should not be called for another tenant")

    monkeypatch.setattr(
        paystack,
        "verify_rent_payment",
        should_not_run
    )

    response = client.post(
        "/payments/paystack/verify",
        headers=headers,
        json={"reference": "another_tenant_reference"}
    )

    assert response.status_code == 404


def test_failed_paystack_payment_is_not_saved(
    client, db_session, monkeypatch
):
    tenant, headers = create_test_tenant(db_session)

    checkout = PaystackCheckout(
        reference="rent_failed_test",
        amount=15000,
        month_paid_for=date.today().strftime("%Y-%m"),
        tenant_id=tenant.id
    )

    db_session.add(checkout)
    db_session.commit()

    def fake_verify(reference, amount_kes):
        raise paystack.PaystackError("Payment was not successful")

    monkeypatch.setattr(
        paystack,
        "verify_rent_payment",
        fake_verify
    )

    response = client.post(
        "/payments/paystack/verify",
        headers=headers,
        json={"reference": "rent_failed_test"}
    )

    assert response.status_code == 400
    assert db_session.query(Payment).count() == 0


def test_payment_reference_cannot_be_recorded_twice(
    client, db_session, monkeypatch
):
    tenant, headers = create_test_tenant(db_session)

    checkout = PaystackCheckout(
        reference="rent_duplicate_test",
        amount=15000,
        month_paid_for=date.today().strftime("%Y-%m"),
        tenant_id=tenant.id
    )

    db_session.add(checkout)
    db_session.commit()

    monkeypatch.setattr(
        paystack,
        "verify_rent_payment",
        lambda reference, amount_kes: {
            "status": "success",
            "reference": reference,
            "amount": 1500000,
            "currency": "KES"
        }
    )

    first = client.post(
        "/payments/paystack/verify",
        headers=headers,
        json={"reference": "rent_duplicate_test"}
    )

    second = client.post(
        "/payments/paystack/verify",
        headers=headers,
        json={"reference": "rent_duplicate_test"}
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["id"] == second.json()["id"]
    assert db_session.query(Payment).count() == 1


def test_tenant_cannot_pay_more_than_the_remaining_rent(
    client, db_session, monkeypatch
):
    tenant, headers = create_test_tenant(db_session)

    existing_payment = Payment(
        amount=15000,
        date_paid=date.today(),
        method="M-Pesa",
        month_paid_for=date.today().strftime("%Y-%m"),
        tenant_id=tenant.id
    )

    db_session.add(existing_payment)
    db_session.commit()

    def should_not_run(email, amount_kes):
        pytest.fail("Checkout should not start when rent is already paid")

    monkeypatch.setattr(
        paystack,
        "create_rent_checkout",
        should_not_run
    )

    response = client.post(
        "/payments/paystack/checkout",
        headers=headers
    )

    assert response.status_code == 400
