from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Property, Tenant, Unit, User
from app.routers.payments import get_rent_status
from app.schemas import TenantCreate, TenantMoveOut, TenantOut
from app.security import get_current_user

router = APIRouter(prefix="/tenants", tags=["tenants"])


def tenant_to_dict(tenant):
    """Everything the Tenants page shows for one tenant."""
    month = date.today().strftime("%Y-%m")      # e.g. "2026-12"

    return {
        "id": tenant.id,
        "full_name": tenant.full_name,
        "phone": tenant.phone,
        "id_number": tenant.id_number,
        "email": tenant.email,
        "move_in_date": tenant.move_in_date,
        "move_out_date": tenant.move_out_date,
        "notice_given_on": tenant.notice_given_on,
        "planned_move_out": tenant.planned_move_out,
        "unit_id": tenant.unit.id,
        "unit_number": tenant.unit.unit_number,
        "property_name": tenant.unit.property.name,
        "monthly_rent": tenant.unit.monthly_rent,
        "rent_status": get_rent_status(tenant, month),
    }

@router.post("/", response_model=TenantOut, status_code=status.HTTP_201_CREATED)
def create_tenant(
    tenant: TenantCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    unit = (
        db.query(Unit)
        .join(Property)
        .filter(
            Unit.id == tenant.unit_id,
            Property.owner_id == current_user.id
        )
        .first()
    )
    if not unit:
        raise HTTPException(status_code=404, detail="Unit not found")

    someone_living_there = db.query(Tenant).filter(
        Tenant.unit_id == unit.id,
        or_(
            Tenant.move_out_date.is_(None),
            Tenant.move_out_date >= tenant.move_in_date
        )
    ).first()

    if someone_living_there:
        raise HTTPException(status_code=400, detail="This unit is not vacant")

    new_tenant = Tenant(
        full_name=tenant.full_name,
        phone=tenant.phone,
        id_number=tenant.id_number,
        email=str(tenant.email).strip().lower() if tenant.email else None,
        move_in_date=tenant.move_in_date,
        unit_id=unit.id
    )

    db.add(new_tenant)
    db.commit()
    db.refresh(new_tenant)

    return tenant_to_dict(new_tenant)

@router.get("/", response_model=list[TenantOut])
def get_tenants(
    search: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = (
        db.query(Tenant)
        .join(Unit)
        .join(Property)
        .filter(Property.owner_id == current_user.id)
        .filter(
            or_(
                Tenant.move_out_date.is_(None),
                Tenant.move_out_date >= date.today()
            )
        )
    )

    if search:
        text = f"%{search}%"
        query = query.filter(
            or_(
                Tenant.full_name.ilike(text),
                Unit.unit_number.ilike(text),
                Property.name.ilike(text)
            )
        )

    tenants = query.order_by(Tenant.full_name).all()

    return [tenant_to_dict(t) for t in tenants]

# Tenant move-out
@router.put("/{tenant_id}/move-out", response_model=TenantOut)
def move_out_tenant(
    tenant_id: int,
    data: TenantMoveOut,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    tenant = (
        db.query(Tenant)
        .join(Unit)
        .join(Property)
        .filter(
            Tenant.id == tenant_id,
            Property.owner_id == current_user.id
        )
        .first()
    )

    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    if tenant.move_out_date is not None:
        raise HTTPException(status_code=400, detail="This tenant already has a move-out date")

    if data.move_out_date < tenant.move_in_date:
        raise HTTPException(status_code=400, detail="Move-out date cannot be before the move-in date")

    tenant.move_out_date = data.move_out_date

    db.commit()
    db.refresh(tenant)

    return tenant_to_dict(tenant) 