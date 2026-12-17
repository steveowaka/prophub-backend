from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Property, User
from app.schemas import PropertyCreate, PropertyUpdate, PropertyOut
from app.security import get_current_user


router = APIRouter(prefix="/properties", tags=["properties"])


# CREATE PROPERTY
@router.post(
    "/",
    response_model=PropertyOut,
    status_code=status.HTTP_201_CREATED
)
def create_property(
    property_data: PropertyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    new_property = Property(
        name=property_data.name,
        location=property_data.location,
        owner_id=current_user.id
    )

    db.add(new_property)
    db.commit()
    db.refresh(new_property)

    return new_property


# GET ALL PROPERTIES
@router.get("/", response_model=list[PropertyOut])
def get_properties(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    properties = db.query(Property).filter(
        Property.owner_id == current_user.id
    ).all()

    return properties


# GET ONE PROPERTY
@router.get("/{property_id}", response_model=PropertyOut)
def get_property(
    property_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    property = db.query(Property).filter(
        Property.id == property_id,
        Property.owner_id == current_user.id
    ).first()

    if not property:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Property not found"
        )

    return property


# UPDATE PROPERTY
@router.put("/{property_id}", response_model=PropertyOut)
def update_property(
    property_id: int,
    property_data: PropertyUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    property = db.query(Property).filter(
        Property.id == property_id,
        Property.owner_id == current_user.id
    ).first()

    if not property:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Property not found"
        )

    update_data = property_data.model_dump(exclude_unset=True, exclude_none=True)

    for key, value in update_data.items():
        setattr(property, key, value)

    db.commit()
    db.refresh(property)

    return property


# DELETE PROPERTY
@router.delete("/{property_id}")
def delete_property(
    property_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    property = db.query(Property).filter(
        Property.id == property_id,
        Property.owner_id == current_user.id
    ).first()

    if not property:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Property not found"
        )

    db.delete(property)
    db.commit()

    return {"message": "Property deleted successfully"}