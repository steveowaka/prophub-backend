
from datetime import date
from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr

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
    mpesa_code: str = None
    month_paid_for: str
    tenant_id: int


class PaymentOut(BaseModel):
    id: int
    amount: int
    date_paid: date
    method: str
    mpesa_code: str = None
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