from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import NotFoundError
from app.models.purchase_order import POLineItem, PurchaseOrder
from app.schemas.common import PaginatedResponse
from app.schemas.purchase_order import PurchaseOrderCreate, PurchaseOrderRead, PurchaseOrderUpdate

router = APIRouter(prefix="/purchase-orders", tags=["purchase-orders"])


@router.get("", response_model=PaginatedResponse[PurchaseOrderRead])
async def list_pos(
    vendor_id: int | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    query = select(PurchaseOrder).options(selectinload(PurchaseOrder.line_items))
    if vendor_id:
        query = query.where(PurchaseOrder.vendor_id == vendor_id)
    total_q = select(PurchaseOrder.id)
    if vendor_id:
        total_q = total_q.where(PurchaseOrder.vendor_id == vendor_id)
    total = len((await db.execute(total_q)).scalars().all())
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    return PaginatedResponse(
        items=result.scalars().all(),
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )


@router.post("", response_model=PurchaseOrderRead)
async def create_po(data: PurchaseOrderCreate, db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    po = PurchaseOrder(
        po_number=data.po_number,
        vendor_id=data.vendor_id,
        company_code=data.company_code,
        total_amount=data.total_amount,
        currency=data.currency,
        po_date=data.po_date,
        tolerance_pct=data.tolerance_pct,
    )
    db.add(po)
    await db.flush()
    for item in data.line_items:
        li = POLineItem(purchase_order_id=po.id, **item.model_dump())
        db.add(li)
    await db.refresh(po)
    return po


@router.get("/{po_id}", response_model=PurchaseOrderRead)
async def get_po(po_id: int, db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    result = await db.execute(
        select(PurchaseOrder).options(selectinload(PurchaseOrder.line_items)).where(PurchaseOrder.id == po_id)
    )
    po = result.scalar_one_or_none()
    if not po:
        raise NotFoundError("PurchaseOrder", po_id)
    return po


@router.patch("/{po_id}", response_model=PurchaseOrderRead)
async def update_po(
    po_id: int, data: PurchaseOrderUpdate, db: AsyncSession = Depends(get_db), _=Depends(get_current_user)
):
    result = await db.execute(select(PurchaseOrder).where(PurchaseOrder.id == po_id))
    po = result.scalar_one_or_none()
    if not po:
        raise NotFoundError("PurchaseOrder", po_id)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(po, field, value)
    await db.flush()
    await db.refresh(po)
    return po
