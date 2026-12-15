from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Unit, Property, Tenant, User
from app.schemas import UnitCreate, UnitUpdate, UnitOut
from app.security import get_current_user

router = APIRouter(prefix="/units", tags=["units"])


# Create a unit
@router.post("/", response_model=UnitOut, status_code=status.HTTP_201_CREATED)
def create_unit(
    unit: UnitCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    property = db.query(Property).filter(
        Property.id == unit.property_id,
        Property.owner_id == current_user.id
    ).first()

    if not property:
        raise HTTPException(status_code=404, detail="Property not found")

    existing_unit = db.query(Unit).filter(
        Unit.property_id == unit.property_id,
        Unit.unit_number == unit.unit_number
    ).first()

    if existing_unit:
        raise HTTPException(status_code=400, detail="Unit already exists")

    new_unit = Unit(
        unit_number=unit.unit_number,
        monthly_rent=unit.monthly_rent,
        property_id=unit.property_id
    )

    db.add(new_unit)
    db.commit()
    db.refresh(new_unit)

    return new_unit


# Get all units belonging to the logged-in user
@router.get("/", response_model=list[UnitOut])
def get_units(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return (
        db.query(Unit)
        .join(Property)
        .filter(Property.owner_id == current_user.id)
        .all()
    )


# Get vacant units
@router.get("/vacant", response_model=list[UnitOut])
def get_vacant_units(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return (
        db.query(Unit)
        .join(Property)
        .filter(Property.owner_id == current_user.id)
        .filter(~Unit.tenants.any(Tenant.move_out_date.is_(None)))
        .all()
    )


# Get one unit
@router.get("/{unit_id}", response_model=UnitOut)
def get_unit(
    unit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    unit = (
        db.query(Unit)
        .join(Property)
        .filter(
            Unit.id == unit_id,
            Property.owner_id == current_user.id
        )
        .first()
    )

    if not unit:
        raise HTTPException(status_code=404, detail="Unit not found")

    return unit


# Update a unit
@router.put("/{unit_id}", response_model=UnitOut)
def update_unit(
    unit_id: int,
    unit_data: UnitUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    unit = (
        db.query(Unit)
        .join(Property)
        .filter(
            Unit.id == unit_id,
            Property.owner_id == current_user.id
        )
        .first()
    )

    if not unit:
        raise HTTPException(status_code=404, detail="Unit not found")

    updates = unit_data.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=400,
            detail="No update data provided"
        )

    if "unit_number" in updates:
        duplicate = db.query(Unit).filter(
            Unit.property_id == unit.property_id,
            Unit.unit_number == updates["unit_number"],
            Unit.id != unit.id
        ).first()

        if duplicate:
            raise HTTPException(status_code=400, detail="Unit already exists")

    for key, value in updates.items():
        if value is None:
            raise HTTPException(
                status_code=400,
                detail=f"{key} cannot be empty"
            )

        setattr(unit, key, value)

    db.commit()
    db.refresh(unit)

    return unit


# Delete a unit
@router.delete("/{unit_id}")
def delete_unit(
    unit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    unit = (
        db.query(Unit)
        .join(Property)
        .filter(
            Unit.id == unit_id,
            Property.owner_id == current_user.id
        )
        .first()
    )

    if not unit:
        raise HTTPException(status_code=404, detail="Unit not found")

    if unit.tenants:
        raise HTTPException(
            status_code=400,
            detail="Cannot delete a unit with tenant records"
        )

    db.delete(unit)
    db.commit()

    return {"message": "Unit deleted successfully"}
