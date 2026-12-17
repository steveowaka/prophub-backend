from datetime import date
import hashlib
import hmac
import json
import os

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Payment,
    Tenant,
    User,
    PaystackCheckout,
)
from app.schemas import (
    PaymentCreate,
    PaymentOut,
    PaystackVerifyRequest,
)
from app.security import get_current_user, get_current_tenant
from app.services import paystack

router = APIRouter(prefix="/payments", tags=["payments"])

def get_rent_status(tenant, month):
    rent = tenant.unit.monthly_rent
    total = 0

    for p in tenant.payments:
        if p.month_paid_for == month:
            total = total + p.amount

    if total >= rent:
        return "Paid"

    parts = month.split("-")
    year = int(parts[0])
    m = int(parts[1])

    due_date = date(year, m, tenant.rent_due_day)

    if date.today() > due_date:
        return "Overdue"
    else:
        return "Pending"

# Existing landlord payment endpoint
@router.post("/", response_model=PaymentOut)
def record_payment(
    payment: PaymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    tenant = db.query(Tenant).filter(Tenant.id == payment.tenant_id).first()

    if tenant is None:
        raise HTTPException(status_code=404, detail="Tenant not found")

    if tenant.unit.property.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    new_payment = Payment(
        amount=payment.amount,
        date_paid=payment.date_paid,
        method=payment.method,
        mpesa_code=payment.mpesa_code,
        month_paid_for=payment.month_paid_for,
        tenant_id=payment.tenant_id
    )

    db.add(new_payment)
    db.commit()
    db.refresh(new_payment)

    return new_payment

# Existing landlord payment history endpoint
@router.get("/", response_model=list[PaymentOut])
def get_payments(
    tenant_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    all_payments = db.query(Payment).all()
    my_payments = []

    for p in all_payments:
        if p.tenant.unit.property.owner_id == current_user.id:
            if tenant_id is None or p.tenant_id == tenant_id:
                my_payments.append(p)

    return my_payments

# Tenant starts paying rent through Paystack
@router.post("/paystack/checkout")
def paystack_checkout(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
):
    if not tenant.email:
        raise HTTPException(
            status_code=400,
            detail="Your tenancy does not have an email address"
        )

    month = date.today().strftime("%Y-%m")

    total_paid = (
        db.query(func.coalesce(func.sum(Payment.amount), 0))
        .filter(
            Payment.tenant_id == tenant.id,
            Payment.month_paid_for == month
        )
        .scalar()
    )

    amount_due = tenant.unit.monthly_rent - total_paid

    if amount_due <= 0:
        raise HTTPException(
            status_code=400,
            detail="Your rent for this month is already paid"
        )

    try:
        checkout = paystack.create_rent_checkout(
            email=tenant.email,
            amount_kes=amount_due
        )
    except (paystack.PaystackError, ValueError) as error:
        raise HTTPException(
            status_code=502,
            detail=str(error)
        )

    if not checkout.get("authorization_url"):
        raise HTTPException(
            status_code=502,
            detail="Paystack did not return a checkout URL"
        )

    pending_checkout = PaystackCheckout(
        reference=checkout["reference"],
        amount=amount_due,
        month_paid_for=month,
        tenant_id=tenant.id
    )

    db.add(pending_checkout)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This payment reference already exists"
        )

    return {
        "message": "Checkout created successfully",
        "reference": checkout["reference"],
        "authorization_url": checkout["authorization_url"],
        "access_code": checkout["access_code"],
        "amount": amount_due,
        "currency": "KES",
        "month_paid_for": month
    }

# Tenant verifies payment after completing Paystack checkout
@router.post("/paystack/verify", response_model=PaymentOut)
def verify_paystack_payment(
    payload: PaystackVerifyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
):
    reference = payload.reference.strip()

    if not reference:
        raise HTTPException(
            status_code=400,
            detail="Payment reference is required"
        )

    # Check whether this reference was already recorded.
    existing_payment = (
        db.query(Payment)
        .filter(Payment.paystack_reference == reference)
        .first()
    )

    if existing_payment:
        if existing_payment.tenant_id != tenant.id:
            raise HTTPException(
                status_code=404,
                detail="Payment reference not found"
            )

        return existing_payment

    # Find the checkout and make sure it belongs to this tenant.
    checkout = (
        db.query(PaystackCheckout)
        .filter(
            PaystackCheckout.reference == reference,
            PaystackCheckout.tenant_id == tenant.id
        )
        .first()
    )

    if checkout is None:
        raise HTTPException(
            status_code=404,
            detail="Checkout not found"
        )

    # Ask Paystack to verify the transaction.
    try:
        payment_data = paystack.verify_rent_payment(
            reference=reference,
            amount_kes=checkout.amount
        )
    except (paystack.PaystackError, ValueError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    # Only save the payment after Paystack confirms it.
    new_payment = Payment(
        amount=checkout.amount,
        date_paid=date.today(),
        method="Paystack",
        mpesa_code=None,
        paystack_reference=reference,
        month_paid_for=checkout.month_paid_for,
        tenant_id=tenant.id
    )

    db.add(new_payment)
    db.delete(checkout)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()

        # If another request already saved this reference,
        # return that payment instead of recording it again.
        existing_payment = (
            db.query(Payment)
            .filter(Payment.paystack_reference == reference)
            .first()
        )

        if existing_payment and existing_payment.tenant_id == tenant.id:
            return existing_payment

        raise HTTPException(
            status_code=409,
            detail="This payment has already been recorded"
        )

    db.refresh(new_payment)

    return new_payment


# Paystack server-to-server notification endpoint.
@router.post("/paystack/webhook")
async def paystack_webhook(
    request: Request,
    db: Session = Depends(get_db),
):
    body = await request.body()
    signature = request.headers.get("x-paystack-signature", "")
    secret = os.getenv("PAYSTACK_SECRET_KEY")

    if not secret:
        raise HTTPException(
            status_code=503,
            detail="Paystack webhook is not configured"
        )

    expected_signature = hmac.new(
        secret.encode("utf-8"),
        body,
        hashlib.sha512
    ).hexdigest()

    if not signature or not hmac.compare_digest(
        expected_signature,
        signature
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid Paystack webhook signature"
        )

    try:
        event = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid webhook payload"
        )

    if event.get("event") != "charge.success":
        return {"status": "ignored"}

    data = event.get("data") or {}
    reference = data.get("reference")

    if not isinstance(reference, str) or not reference.strip():
        raise HTTPException(
            status_code=400,
            detail="Payment reference is missing"
        )

    reference = reference.strip()

    existing_payment = (
        db.query(Payment)
        .filter(Payment.paystack_reference == reference)
        .first()
    )

    if existing_payment:
        return {"status": "already_processed"}

    checkout = (
        db.query(PaystackCheckout)
        .filter(PaystackCheckout.reference == reference)
        .first()
    )

    if checkout is None:
        # A valid webhook may arrive after the browser verification
        # has already processed and deleted the pending checkout.
        return {"status": "checkout_not_found"}

    try:
        verified = paystack.verify_rent_payment(
            reference=reference,
            amount_kes=checkout.amount
        )
    except (paystack.PaystackError, ValueError):
        raise HTTPException(
            status_code=400,
            detail="Paystack transaction could not be verified"
        )

    # The server-side verification is authoritative. The webhook
    # payload alone is not sufficient to create a payment.
    if (
        verified.get("reference") != reference
        or verified.get("status") != "success"
        or verified.get("amount") != checkout.amount * 100
        or verified.get("currency") != "KES"
    ):
        raise HTTPException(
            status_code=400,
            detail="Verified transaction details do not match checkout"
        )

    new_payment = Payment(
        amount=checkout.amount,
        date_paid=date.today(),
        method="Paystack",
        mpesa_code=None,
        paystack_reference=reference,
        month_paid_for=checkout.month_paid_for,
        tenant_id=checkout.tenant_id
    )

    db.add(new_payment)
    db.delete(checkout)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()

        existing_payment = (
            db.query(Payment)
            .filter(Payment.paystack_reference == reference)
            .first()
        )

        if existing_payment:
            return {"status": "already_processed"}

        raise HTTPException(
            status_code=409,
            detail="Payment could not be saved"
        )

    return {"status": "payment_recorded"}
