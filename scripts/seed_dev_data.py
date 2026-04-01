"""
Seed development database with minimal reference data.
Run: python -m scripts.seed_dev_data
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models.approval import ApprovalRule
from app.models.gl_code import GLCode
from app.models.user import User, UserRole
from app.models.vendor import Vendor


async def seed():
    async with AsyncSessionLocal() as db:
        # Users
        users = [
            User(
                email="admin@ap.local",
                full_name="System Admin",
                hashed_password=hash_password("password123"),
                role=UserRole.ADMIN,
            ),
            User(
                email="clerk@ap.local",
                full_name="AP Clerk",
                hashed_password=hash_password("password123"),
                role=UserRole.AP_CLERK,
            ),
            User(
                email="manager@ap.local",
                full_name="Finance Manager",
                hashed_password=hash_password("password123"),
                role=UserRole.FINANCE_MANAGER,
                approval_limit=50000.0,
            ),
            User(
                email="approver@ap.local",
                full_name="Invoice Approver",
                hashed_password=hash_password("password123"),
                role=UserRole.APPROVER,
                approval_limit=10000.0,
            ),
        ]
        for u in users:
            db.add(u)

        # GL Codes
        gl_codes = [
            GLCode(code="6000", description="Office Supplies", department="Operations"),
            GLCode(code="6100", description="Software & Subscriptions", department="IT"),
            GLCode(code="6200", description="Professional Services", department="Finance"),
            GLCode(code="6300", description="Travel & Entertainment", department="Sales"),
            GLCode(code="6400", description="Utilities", department="Facilities"),
            GLCode(code="6500", description="Marketing & Advertising", department="Marketing"),
            GLCode(code="7000", description="Raw Materials", department="Manufacturing"),
            GLCode(code="7100", description="Packaging Materials", department="Manufacturing"),
            GLCode(code="8000", description="Equipment & Machinery", department="Operations"),
            GLCode(code="8100", description="IT Hardware", department="IT"),
        ]
        for gl in gl_codes:
            db.add(gl)

        # Sample vendors
        vendors = [
            Vendor(
                erp_vendor_code="V001",
                legal_name="Acme Supplies Inc.",
                tax_id="12-3456789",
                email="billing@acme.example.com",
                payment_terms="NET30",
                currency="USD",
            ),
            Vendor(
                erp_vendor_code="V002",
                legal_name="TechSoft Solutions Ltd.",
                tax_id="98-7654321",
                email="invoices@techsoft.example.com",
                payment_terms="NET15",
                currency="USD",
            ),
            Vendor(
                erp_vendor_code="V003",
                legal_name="Global Logistics Corp.",
                tax_id="55-1234567",
                email="ap@globallogistics.example.com",
                payment_terms="NET45",
                currency="USD",
            ),
        ]
        for v in vendors:
            db.add(v)

        # Approval rules
        rules = [
            ApprovalRule(
                name="Standard invoices (up to $10k) — Approver",
                min_amount=0.01,
                max_amount=10000.00,
                approver_role=UserRole.APPROVER,
                step_order=1,
            ),
            ApprovalRule(
                name="High-value invoices (>$10k) — Finance Manager",
                min_amount=10000.01,
                approver_role=UserRole.FINANCE_MANAGER,
                step_order=1,
            ),
            ApprovalRule(
                name="No-PO invoices — Finance Manager second step",
                requires_po=False,
                approver_role=UserRole.FINANCE_MANAGER,
                step_order=2,
            ),
        ]
        for r in rules:
            db.add(r)

        await db.commit()
        print("Seed data inserted successfully.")
        print("\nDev credentials:")
        print("  admin@ap.local    / password123  (ADMIN)")
        print("  clerk@ap.local    / password123  (AP_CLERK)")
        print("  manager@ap.local  / password123  (FINANCE_MANAGER)")
        print("  approver@ap.local / password123  (APPROVER)")


if __name__ == "__main__":
    asyncio.run(seed())
