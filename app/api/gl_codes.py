from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.core.exceptions import NotFoundError
from app.models.gl_code import GLCode
from app.models.user import UserRole
from app.schemas.common import PaginatedResponse
from app.schemas.gl_code import GLCodeCreate, GLCodeRead, GLCodeUpdate

router = APIRouter(prefix="/gl-codes", tags=["gl-codes"])


@router.get("", response_model=PaginatedResponse[GLCodeRead])
async def list_gl_codes(
    search: str | None = Query(None),
    active_only: bool = Query(True),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_user),
):
    query = select(GLCode)
    if active_only:
        query = query.where(GLCode.is_active == True)
    if search:
        query = query.where(
            GLCode.code.ilike(f"%{search}%") | GLCode.description.ilike(f"%{search}%")
        )
    count_q = select(GLCode.id)
    if active_only:
        count_q = count_q.where(GLCode.is_active == True)
    total = len((await db.execute(count_q)).scalars().all())
    query = query.order_by(GLCode.code).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    return PaginatedResponse(
        items=result.scalars().all(),
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )


@router.post("", response_model=GLCodeRead, dependencies=[Depends(require_role(UserRole.ADMIN))])
async def create_gl_code(data: GLCodeCreate, db: AsyncSession = Depends(get_db)):
    gl = GLCode(**data.model_dump())
    db.add(gl)
    await db.flush()
    await db.refresh(gl)
    return gl


@router.get("/{gl_code_id}", response_model=GLCodeRead)
async def get_gl_code(gl_code_id: int, db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    result = await db.execute(select(GLCode).where(GLCode.id == gl_code_id))
    gl = result.scalar_one_or_none()
    if not gl:
        raise NotFoundError("GLCode", gl_code_id)
    return gl


@router.patch("/{gl_code_id}", response_model=GLCodeRead, dependencies=[Depends(require_role(UserRole.ADMIN))])
async def update_gl_code(gl_code_id: int, data: GLCodeUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(GLCode).where(GLCode.id == gl_code_id))
    gl = result.scalar_one_or_none()
    if not gl:
        raise NotFoundError("GLCode", gl_code_id)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(gl, field, value)
    await db.flush()
    await db.refresh(gl)
    return gl
