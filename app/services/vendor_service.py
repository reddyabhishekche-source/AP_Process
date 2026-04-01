from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError
from app.models.vendor import Vendor, VendorContact
from app.schemas.vendor import VendorCreate, VendorUpdate


async def get_vendor(db: AsyncSession, vendor_id: int) -> Vendor:
    result = await db.execute(
        select(Vendor).options(selectinload(Vendor.contacts)).where(Vendor.id == vendor_id)
    )
    vendor = result.scalar_one_or_none()
    if not vendor:
        raise NotFoundError("Vendor", vendor_id)
    return vendor


async def list_vendors(db: AsyncSession, search: str | None = None, page: int = 1, page_size: int = 20):
    query = select(Vendor).options(selectinload(Vendor.contacts))
    if search:
        query = query.where(
            or_(
                Vendor.legal_name.ilike(f"%{search}%"),
                Vendor.erp_vendor_code.ilike(f"%{search}%"),
                Vendor.tax_id.ilike(f"%{search}%"),
            )
        )
    total_result = await db.execute(select(Vendor.id).where(*([] if not search else [
        or_(
            Vendor.legal_name.ilike(f"%{search}%"),
            Vendor.erp_vendor_code.ilike(f"%{search}%"),
        )
    ])))
    total = len(total_result.scalars().all())
    query = query.offset((page - 1) * page_size).limit(page_size).order_by(Vendor.legal_name)
    result = await db.execute(query)
    return result.scalars().all(), total


async def create_vendor(db: AsyncSession, data: VendorCreate) -> Vendor:
    vendor = Vendor(
        legal_name=data.legal_name,
        erp_vendor_code=data.erp_vendor_code,
        tax_id=data.tax_id,
        email=data.email,
        payment_terms=data.payment_terms,
        currency=data.currency,
        company_code=data.company_code,
    )
    db.add(vendor)
    await db.flush()

    for contact_data in data.contacts:
        contact = VendorContact(vendor_id=vendor.id, **contact_data.model_dump())
        db.add(contact)

    await db.refresh(vendor)
    return vendor


async def update_vendor(db: AsyncSession, vendor_id: int, data: VendorUpdate) -> Vendor:
    vendor = await get_vendor(db, vendor_id)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(vendor, field, value)
    await db.flush()
    await db.refresh(vendor)
    return vendor


async def fuzzy_find_vendor(db: AsyncSession, name: str, tax_id: str | None = None) -> Vendor | None:
    """Best-effort vendor lookup by name or tax ID for AI matching."""
    if tax_id:
        result = await db.execute(select(Vendor).where(Vendor.tax_id == tax_id))
        vendor = result.scalar_one_or_none()
        if vendor:
            return vendor

    # Simple case-insensitive name match — production would use pg_trgm or embeddings
    result = await db.execute(
        select(Vendor).where(Vendor.legal_name.ilike(f"%{name}%")).limit(1)
    )
    return result.scalar_one_or_none()
