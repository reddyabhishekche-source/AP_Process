from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.common import PaginatedResponse
from app.schemas.vendor import VendorCreate, VendorRead, VendorUpdate
from app.services import vendor_service

router = APIRouter(prefix="/vendors", tags=["vendors"])


@router.get("", response_model=PaginatedResponse[VendorRead])
async def list_vendors(
    search: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    items, total = await vendor_service.list_vendors(db, search=search, page=page, page_size=page_size)
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )


@router.post("", response_model=VendorRead)
async def create_vendor(data: VendorCreate, db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    return await vendor_service.create_vendor(db, data)


@router.get("/{vendor_id}", response_model=VendorRead)
async def get_vendor(vendor_id: int, db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    return await vendor_service.get_vendor(db, vendor_id)


@router.patch("/{vendor_id}", response_model=VendorRead)
async def update_vendor(
    vendor_id: int,
    data: VendorUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    return await vendor_service.update_vendor(db, vendor_id, data)
