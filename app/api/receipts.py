from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import NotFoundError
from app.models.receipt import Receipt, ReceiptLineItem
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.receipt import ReceiptCreate, ReceiptRead, ReceiptUpdate

router = APIRouter(prefix="/receipts", tags=["receipts"])


@router.get("", response_model=PaginatedResponse[ReceiptRead])
async def list_receipts(
    po_id: int | None = Query(None),
    vendor_id: int | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    query = select(Receipt).options(selectinload(Receipt.line_items))
    if po_id:
        query = query.where(Receipt.po_id == po_id)
    if vendor_id:
        query = query.where(Receipt.vendor_id == vendor_id)
    count_q = select(Receipt.id)
    if po_id:
        count_q = count_q.where(Receipt.po_id == po_id)
    if vendor_id:
        count_q = count_q.where(Receipt.vendor_id == vendor_id)
    total = len((await db.execute(count_q)).scalars().all())
    query = query.order_by(Receipt.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    return PaginatedResponse(
        items=result.scalars().all(),
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )


@router.post("", response_model=ReceiptRead)
async def create_receipt(
    data: ReceiptCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    receipt = Receipt(
        po_id=data.po_id,
        vendor_id=data.vendor_id,
        receipt_number=data.receipt_number,
        received_date=data.received_date,
        received_by_id=current_user.id,
        document_id=data.document_id,
        location=data.location,
    )
    db.add(receipt)
    await db.flush()

    for item_data in data.line_items:
        li = ReceiptLineItem(receipt_id=receipt.id, **item_data.model_dump())
        db.add(li)

    # Update PO line quantities if line items reference PO lines
    if data.line_items:
        await _update_po_line_quantities(db, data.line_items)

    await db.refresh(receipt)
    return receipt


@router.get("/{receipt_id}", response_model=ReceiptRead)
async def get_receipt(receipt_id: int, db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    result = await db.execute(
        select(Receipt).options(selectinload(Receipt.line_items)).where(Receipt.id == receipt_id)
    )
    receipt = result.scalar_one_or_none()
    if not receipt:
        raise NotFoundError("Receipt", receipt_id)
    return receipt


@router.patch("/{receipt_id}", response_model=ReceiptRead)
async def update_receipt(
    receipt_id: int,
    data: ReceiptUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    result = await db.execute(select(Receipt).where(Receipt.id == receipt_id))
    receipt = result.scalar_one_or_none()
    if not receipt:
        raise NotFoundError("Receipt", receipt_id)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(receipt, field, value)
    await db.flush()
    await db.refresh(receipt)
    return receipt


async def _update_po_line_quantities(db: AsyncSession, line_items) -> None:
    """Increment quantity_received on PO line items when a receipt is created."""
    from app.models.purchase_order import POLineItem

    for item in line_items:
        if item.po_line_item_id and item.quantity_received:
            result = await db.execute(
                select(POLineItem).where(POLineItem.id == item.po_line_item_id)
            )
            po_line = result.scalar_one_or_none()
            if po_line:
                po_line.quantity_received = float(po_line.quantity_received or 0) + float(
                    item.quantity_received
                )
