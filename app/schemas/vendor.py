from datetime import datetime

from pydantic import BaseModel, EmailStr

from app.models.vendor import VendorStatus


class VendorContactCreate(BaseModel):
    name: str
    email: EmailStr | None = None
    phone: str | None = None
    is_primary: bool = False


class VendorContactRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    name: str
    email: str | None
    phone: str | None
    is_primary: bool


class VendorCreate(BaseModel):
    legal_name: str
    erp_vendor_code: str | None = None
    tax_id: str | None = None
    email: str | None = None
    payment_terms: str | None = None
    currency: str = "USD"
    company_code: str | None = None
    contacts: list[VendorContactCreate] = []


class VendorUpdate(BaseModel):
    legal_name: str | None = None
    erp_vendor_code: str | None = None
    tax_id: str | None = None
    email: str | None = None
    payment_terms: str | None = None
    currency: str | None = None
    status: VendorStatus | None = None


class VendorRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    erp_vendor_code: str | None
    legal_name: str
    tax_id: str | None
    email: str | None
    payment_terms: str | None
    currency: str
    company_code: str | None
    status: VendorStatus
    created_at: datetime
    contacts: list[VendorContactRead] = []
