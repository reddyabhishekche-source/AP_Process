"""
ERP integration client — thin HTTP wrapper.
Swap this file to support different ERP backends (SAP, NetSuite, Dynamics, etc.).
"""

import logging
from abc import ABC, abstractmethod

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class BaseERPClient(ABC):
    @abstractmethod
    async def post_invoice(self, payload: dict) -> str:
        """Post invoice to ERP. Returns the ERP-assigned invoice ID."""

    @abstractmethod
    async def get_vendor(self, erp_vendor_code: str) -> dict | None:
        """Fetch vendor master data from ERP."""

    @abstractmethod
    async def get_purchase_order(self, po_number: str) -> dict | None:
        """Fetch PO from ERP."""


class GenericHTTPERPClient(BaseERPClient):
    """Generic REST-based ERP client. Override methods for ERP-specific formatting."""

    def __init__(self) -> None:
        self._base_url = settings.erp_base_url.rstrip("/")
        self._headers = {
            "Authorization": f"Bearer {settings.erp_api_key}",
            "Content-Type": "application/json",
        }

    async def post_invoice(self, payload: dict) -> str:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{self._base_url}/invoices",
                json=payload,
                headers=self._headers,
            )
            response.raise_for_status()
            return response.json().get("erp_invoice_id") or response.json().get("id")

    async def get_vendor(self, erp_vendor_code: str) -> dict | None:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(
                f"{self._base_url}/vendors/{erp_vendor_code}",
                headers=self._headers,
            )
            if response.status_code == 404:
                return None
            response.raise_for_status()
            return response.json()

    async def get_purchase_order(self, po_number: str) -> dict | None:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(
                f"{self._base_url}/purchase-orders/{po_number}",
                headers=self._headers,
            )
            if response.status_code == 404:
                return None
            response.raise_for_status()
            return response.json()


class NoOpERPClient(BaseERPClient):
    """Stub client used when ERP sync is disabled (dev/test)."""

    async def post_invoice(self, payload: dict) -> str:
        logger.info("NoOpERPClient: would post invoice %s", payload.get("invoice_number"))
        return f"NOOP-{payload.get('invoice_number', 'unknown')}"

    async def get_vendor(self, erp_vendor_code: str) -> dict | None:
        return None

    async def get_purchase_order(self, po_number: str) -> dict | None:
        return None


def get_erp_client() -> BaseERPClient:
    if not settings.erp_sync_enabled or not settings.erp_base_url:
        return NoOpERPClient()
    return GenericHTTPERPClient()
