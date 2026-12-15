
from fastapi import APIRouter, Depends, HTTPException
from datetime import date
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Payment, Tenant, User
from app.schemas import PaymentCreate, PaymentOut
from app.security import get_current_user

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
