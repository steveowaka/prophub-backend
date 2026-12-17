
from typing import Literal
from datetime import date, datetime
from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8)
    role: Literal["landlord", "tenant"] = "landlord"


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: str = "landlord"

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class GoogleAuthRequest(BaseModel):
    credential: str


class PaymentCreate(BaseModel):
    amount: int
    date_paid: date
    method: str
    mpesa_code: str | None = None
    month_paid_for: str
    tenant_id: int


class PaymentOut(BaseModel):
    id: int
    amount: int
    date_paid: date
    method: str
    mpesa_code: str | None = None
    paystack_reference: str | None = None
    month_paid_for: str
    tenant_id: int

    class Config:
        from_attributes = True


class PropertyCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    location: str = Field(..., min_length=2, max_length=200)


class PropertyUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=100)
    location: str | None = Field(None, min_length=2, max_length=200)


class PropertyOut(BaseModel):
    id: int
    name: str
    location: str
    owner_id: int

    class Config:
        from_attributes = True


class UnitCreate(BaseModel):
    unit_number: str = Field(..., min_length=1, max_length=20)
    monthly_rent: int = Field(..., gt=0)
    property_id: int


class UnitUpdate(BaseModel):
    unit_number: str | None = Field(None, min_length=1, max_length=20)
    monthly_rent: int | None = Field(None, gt=0)


class UnitOut(BaseModel):
    id: int
    unit_number: str
    monthly_rent: int
    property_id: int

    class Config:
        from_attributes = True


# Dashboard

class NotPaidTenant(BaseModel):
    tenant_id: int
    tenant_name: str
    unit: str
    rent: int
    status: str
    days_late: int


class DashboardSummary(BaseModel):
    month: str
    rent_expected: int
    rent_collected: int
    unpaid_tenants: int
    amount_owed: int
    units_total: int
    units_occupied: int
    units_vacant: int
    properties_total: int
    not_paid: list[NotPaidTenant]


# Tenants

class TenantCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    phone: str = Field(..., pattern=r"^0[17]\d{8}$")
    id_number: str = Field(..., pattern=r"^\d{6,10}$")
    email: EmailStr | None = None
    unit_id: int
    move_in_date: date


class TenantOut(BaseModel):
    id: int
    full_name: str
    phone: str
    id_number: str
    email: str | None = None
    move_in_date: date
    move_out_date: date | None = None
    notice_given_on: date | None = None
    planned_move_out: date | None = None
    unit_id: int
    unit_number: str
    property_name: str
    monthly_rent: int
    rent_status: str


class TenantMoveOut(BaseModel):
    move_out_date: date


# Tenant Portal

class TenantMeOut(BaseModel):
    id: int
    full_name: str
    email: str
    phone: str
    unit_id: int
    unit_number: str
    monthly_rent: int
    property_id: int
    property_name: str
    property_location: str
    rent_due_day: int = 5
    rent_status: str
    notice_given_on: date | None = None
    planned_move_out: date | None = None


class MoveOutNoticeCreate(BaseModel):
    planned_move_out: date


class PaystackVerifyRequest(BaseModel):
    reference: str = Field(..., min_length=1)


# Maintenance Requests

class MaintenanceRequestCreate(BaseModel):
    description: str = Field(..., min_length=5, max_length=1000)


class MaintenanceRequestOut(BaseModel):
    id: int
    description: str
    status: str
    created_at: datetime
    tenant_id: int

    class Config:
        from_attributes = True


class MaintenanceRequestLandlordOut(MaintenanceRequestOut):
    tenant_name: str
    unit_number: str
    property_name: str
