from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Property, Tenant, Unit, User
from app.routers.payments import get_rent_status
from app.schemas import TenantCreate, TenantOut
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
        "move_in_date": tenant.move_in_date,
        "move_out_date": tenant.move_out_date,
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