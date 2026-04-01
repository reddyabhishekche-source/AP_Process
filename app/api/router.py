from fastapi import APIRouter

from app.api import admin, approvals, auth, documents, invoices, purchase_orders, users, vendors

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(vendors.router)
api_router.include_router(invoices.router)
api_router.include_router(approvals.router)
api_router.include_router(purchase_orders.router)
api_router.include_router(documents.router)
api_router.include_router(admin.router)
