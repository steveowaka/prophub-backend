from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Payment, Tenant, User
from app.schemas import MoveOutNoticeCreate, TenantMeOut, PaymentOut
from app.security import get_current_tenant, get_current_user

router = APIRouter(prefix="/tenant", tags=["tenant"])


def _get_rent_status(db: Session, tenant_id: int, monthly_rent: int) -> str:
    current_month = date.today().strftime("%Y-%m")
    total_paid = (
        db.query(func.coalesce(func.sum(Payment.amount), 0))
        .filter(
            Payment.tenant_id == tenant_id,
            Payment.month_paid_for == current_month,
        )
        .scalar()
    )
    return "Paid" if total_paid >= monthly_rent else "Pending"


def _build_tenant_me(
    tenant: Tenant,
    current_user: User,
    db: Session,
) -> TenantMeOut:
    unit = tenant.unit
    prop = unit.property if unit else None
    if not unit or not prop:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assigned unit or property not found",
        )

    rent_status = _get_rent_status(db, tenant.id, unit.monthly_rent)

    return TenantMeOut(
        id=tenant.id,
        full_name=tenant.full_name,
        email=tenant.email or current_user.email,
        phone=tenant.phone,
        unit_id=unit.id,
        unit_number=unit.unit_number,
        monthly_rent=unit.monthly_rent,
        property_id=prop.id,
        property_name=prop.name,
        property_location=prop.location,
        rent_due_day=tenant.rent_due_day or 5,
        rent_status=rent_status,
        notice_given_on=tenant.notice_given_on,
        planned_move_out=tenant.planned_move_out,
    )


@router.get("/payments", response_model=list[PaymentOut])
def get_my_payment_history(
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant),
):
    return (
        db.query(Payment)
        .filter(Payment.tenant_id == tenant.id)
        .order_by(Payment.date_paid.desc(), Payment.id.desc())
        .all()
    )


@router.get("/me", response_model=TenantMeOut)
def get_my_tenancy(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
):
    return _build_tenant_me(tenant, current_user, db)


@router.post("/move-out", response_model=TenantMeOut)
def submit_move_out_notice(
    payload: MoveOutNoticeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
):
    if payload.planned_move_out < date.today():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Planned move-out date cannot be in the past",
        )

    tenant.notice_given_on = date.today()
    tenant.planned_move_out = payload.planned_move_out
    db.commit()
    db.refresh(tenant)

    return _build_tenant_me(tenant, current_user, db)