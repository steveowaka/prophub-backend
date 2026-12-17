
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import MaintenanceRequest, Tenant, Unit, Property
from app.schemas import (
    MaintenanceRequestCreate,
    MaintenanceRequestOut,
    MaintenanceRequestLandlordOut,
)
from app.security import get_current_user, get_current_tenant


router = APIRouter(prefix="/maintenance", tags=["maintenance"])


# 1. Tenant submits a maintenance request
@router.post(
    "/",
    response_model=MaintenanceRequestOut,
    status_code=status.HTTP_201_CREATED,
)
def create_maintenance_request(
    payload: MaintenanceRequestCreate,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant),
):
    new_request = MaintenanceRequest(
        description=payload.description,
        tenant_id=tenant.id,
    )

    db.add(new_request)
    db.commit()
    db.refresh(new_request)

    return new_request


# 2. Tenant views their own maintenance requests
@router.get("/my-requests", response_model=list[MaintenanceRequestOut])
def get_my_maintenance_requests(
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant),
):
    requests = (
        db.query(MaintenanceRequest)
        .filter(MaintenanceRequest.tenant_id == tenant.id)
        .order_by(MaintenanceRequest.created_at.desc())
        .all()
    )

    return requests


# 3. Landlord views maintenance requests for their properties
@router.get("/", response_model=list[MaintenanceRequestLandlordOut])
def get_landlord_maintenance_requests(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if current_user.role != "landlord":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only landlords can view all property maintenance requests",
        )

    requests = (
        db.query(MaintenanceRequest, Tenant, Unit, Property)
        .join(Tenant, MaintenanceRequest.tenant_id == Tenant.id)
        .join(Unit, Tenant.unit_id == Unit.id)
        .join(Property, Unit.property_id == Property.id)
        .filter(Property.owner_id == current_user.id)
        .order_by(MaintenanceRequest.created_at.desc())
        .all()
    )

    return [
        {
            "id": maintenance_request.id,
            "description": maintenance_request.description,
            "status": maintenance_request.status,
            "created_at": maintenance_request.created_at,
            "tenant_id": tenant.id,
            "tenant_name": tenant.full_name,
            "unit_number": unit.unit_number,
            "property_name": property.name,
        }
        for maintenance_request, tenant, unit, property in requests
    ]


# 4. Landlord marks a maintenance request as resolved
@router.patch("/{request_id}/resolve", response_model=MaintenanceRequestOut)
def resolve_maintenance_request(
    request_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if current_user.role != "landlord":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only landlords can resolve maintenance requests",
        )

    maintenance_request = (
        db.query(MaintenanceRequest)
        .join(Tenant, MaintenanceRequest.tenant_id == Tenant.id)
        .join(Unit, Tenant.unit_id == Unit.id)
        .join(Property, Unit.property_id == Property.id)
        .filter(
            MaintenanceRequest.id == request_id,
            Property.owner_id == current_user.id,
        )
        .first()
    )

    if maintenance_request is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Maintenance request not found",
        )

    maintenance_request.status = "resolved"

    db.commit()
    db.refresh(maintenance_request)

    return maintenance_request
