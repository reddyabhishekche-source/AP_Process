from datetime import datetime

from pydantic import BaseModel


class GLCodeCreate(BaseModel):
    code: str
    description: str
    department: str | None = None
    cost_center: str | None = None
    company_code: str | None = None
    tax_treatment: str | None = None


class GLCodeUpdate(BaseModel):
    description: str | None = None
    department: str | None = None
    cost_center: str | None = None
    tax_treatment: str | None = None
    is_active: bool | None = None


class GLCodeRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    code: str
    description: str
    department: str | None
    cost_center: str | None
    company_code: str | None
    tax_treatment: str | None
    is_active: bool
    created_at: datetime
