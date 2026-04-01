"""Initial schema

Revision ID: 0001
Revises:
Create Date: 2026-04-01 00:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column(
            "role",
            sa.Enum("AP_CLERK", "APPROVER", "FINANCE_MANAGER", "ADMIN", name="userrole"),
            nullable=False,
        ),
        sa.Column("company_code", sa.String(20), nullable=True),
        sa.Column("approval_limit", sa.Numeric(15, 2), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "vendors",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("erp_vendor_code", sa.String(50), nullable=True),
        sa.Column("legal_name", sa.String(255), nullable=False),
        sa.Column("tax_id", sa.String(50), nullable=True),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("payment_terms", sa.String(50), nullable=True),
        sa.Column("currency", sa.String(3), nullable=False, server_default="USD"),
        sa.Column("company_code", sa.String(20), nullable=True),
        sa.Column(
            "status",
            sa.Enum("ACTIVE", "INACTIVE", "PENDING", "BLOCKED", name="vendorstatus"),
            nullable=False,
            server_default="ACTIVE",
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_vendors_erp_vendor_code", "vendors", ["erp_vendor_code"], unique=True)
    op.create_index("ix_vendors_legal_name", "vendors", ["legal_name"])
    op.create_index("ix_vendors_tax_id", "vendors", ["tax_id"])

    op.create_table(
        "vendor_contacts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("vendor_id", sa.Integer(), sa.ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("phone", sa.String(50), nullable=True),
        sa.Column("is_primary", sa.Boolean(), nullable=False, server_default="false"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "gl_codes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(50), nullable=False),
        sa.Column("description", sa.String(500), nullable=False),
        sa.Column("department", sa.String(100), nullable=True),
        sa.Column("cost_center", sa.String(100), nullable=True),
        sa.Column("company_code", sa.String(20), nullable=True),
        sa.Column("tax_treatment", sa.String(100), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_gl_codes_code", "gl_codes", ["code"], unique=True)

    op.create_table(
        "documents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("filename", sa.String(500), nullable=False),
        sa.Column("content_type", sa.String(100), nullable=False),
        sa.Column("storage_key", sa.String(1000), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=True),
        sa.Column("ocr_text", sa.Text(), nullable=True),
        sa.Column("extraction_payload", sa.Text(), nullable=True),
        sa.Column("source_email_message_id", sa.String(500), nullable=True),
        sa.Column("uploaded_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_key"),
    )

    op.create_table(
        "purchase_orders",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("po_number", sa.String(100), nullable=False),
        sa.Column("vendor_id", sa.Integer(), sa.ForeignKey("vendors.id", ondelete="SET NULL"), nullable=True),
        sa.Column("company_code", sa.String(20), nullable=True),
        sa.Column(
            "status",
            sa.Enum("OPEN", "PARTIALLY_INVOICED", "FULLY_INVOICED", "CLOSED", "CANCELLED", name="postatus"),
            nullable=False,
            server_default="OPEN",
        ),
        sa.Column("total_amount", sa.Numeric(15, 2), nullable=True),
        sa.Column("invoiced_amount", sa.Numeric(15, 2), nullable=False, server_default="0"),
        sa.Column("currency", sa.String(3), nullable=False, server_default="USD"),
        sa.Column("po_date", sa.Date(), nullable=True),
        sa.Column("tolerance_pct", sa.Numeric(5, 2), nullable=False, server_default="5.0"),
        sa.Column("erp_po_id", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("po_number"),
    )
    op.create_index("ix_purchase_orders_po_number", "purchase_orders", ["po_number"])

    op.create_table(
        "po_line_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "purchase_order_id",
            sa.Integer(),
            sa.ForeignKey("purchase_orders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("line_number", sa.Integer(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("quantity_ordered", sa.Numeric(15, 4), nullable=True),
        sa.Column("quantity_received", sa.Numeric(15, 4), nullable=False, server_default="0"),
        sa.Column("quantity_invoiced", sa.Numeric(15, 4), nullable=False, server_default="0"),
        sa.Column("unit_price", sa.Numeric(15, 4), nullable=True),
        sa.Column("amount", sa.Numeric(15, 2), nullable=True),
        sa.Column("gl_code", sa.String(50), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "invoices",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("invoice_number", sa.String(100), nullable=True),
        sa.Column("vendor_id", sa.Integer(), sa.ForeignKey("vendors.id", ondelete="SET NULL"), nullable=True),
        sa.Column("raw_document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="SET NULL"), nullable=True),
        sa.Column("po_id", sa.Integer(), sa.ForeignKey("purchase_orders.id", ondelete="SET NULL"), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "RECEIVED", "OCR_PROCESSING", "PENDING_MATCH", "PENDING_VALIDATION",
                "PENDING_REVIEW", "PENDING_APPROVAL", "APPROVED", "REJECTED",
                "SYNCED_TO_ERP", "ERROR",
                name="invoicestatus",
            ),
            nullable=False,
            server_default="RECEIVED",
        ),
        sa.Column(
            "source_channel",
            sa.Enum("EMAIL", "MANUAL_UPLOAD", "API", name="invoicesourcechannel"),
            nullable=False,
            server_default="EMAIL",
        ),
        sa.Column("invoice_date", sa.Date(), nullable=True),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("currency", sa.String(3), nullable=False, server_default="USD"),
        sa.Column("subtotal", sa.Numeric(15, 2), nullable=True),
        sa.Column("tax_amount", sa.Numeric(15, 2), nullable=True),
        sa.Column("total_amount", sa.Numeric(15, 2), nullable=True),
        sa.Column("extracted_vendor_name", sa.String(255), nullable=True),
        sa.Column("extracted_vendor_tax_id", sa.String(50), nullable=True),
        sa.Column("extraction_confidence", sa.Numeric(5, 4), nullable=True),
        sa.Column("match_confidence", sa.Numeric(5, 4), nullable=True),
        sa.Column("exception_reason", sa.Text(), nullable=True),
        sa.Column("erp_invoice_id", sa.String(100), nullable=True),
        sa.Column("erp_posted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("raw_document_id"),
    )
    op.create_index("ix_invoices_invoice_number", "invoices", ["invoice_number"])
    op.create_index("ix_invoices_vendor_id", "invoices", ["vendor_id"])
    op.create_index("ix_invoices_status", "invoices", ["status"])

    op.create_table(
        "line_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("invoice_id", sa.Integer(), sa.ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False),
        sa.Column("line_number", sa.Integer(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("quantity", sa.Numeric(15, 4), nullable=True),
        sa.Column("unit_price", sa.Numeric(15, 4), nullable=True),
        sa.Column("amount", sa.Numeric(15, 2), nullable=True),
        sa.Column("tax_code", sa.String(50), nullable=True),
        sa.Column("tax_amount", sa.Numeric(15, 2), nullable=True),
        sa.Column("gl_code_id", sa.Integer(), sa.ForeignKey("gl_codes.id", ondelete="SET NULL"), nullable=True),
        sa.Column("cost_center", sa.String(100), nullable=True),
        sa.Column("project_code", sa.String(100), nullable=True),
        sa.Column("po_line_item_id", sa.Integer(), sa.ForeignKey("po_line_items.id", ondelete="SET NULL"), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "receipts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("po_id", sa.Integer(), sa.ForeignKey("purchase_orders.id", ondelete="SET NULL"), nullable=True),
        sa.Column("vendor_id", sa.Integer(), sa.ForeignKey("vendors.id", ondelete="SET NULL"), nullable=True),
        sa.Column("receipt_number", sa.String(100), nullable=True),
        sa.Column("received_date", sa.Date(), nullable=True),
        sa.Column("received_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="SET NULL"), nullable=True),
        sa.Column("location", sa.String(255), nullable=True),
        sa.Column("erp_receipt_id", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_receipts_receipt_number", "receipts", ["receipt_number"])

    op.create_table(
        "receipt_line_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("receipt_id", sa.Integer(), sa.ForeignKey("receipts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("po_line_item_id", sa.Integer(), sa.ForeignKey("po_line_items.id", ondelete="SET NULL"), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("quantity_received", sa.Numeric(15, 4), nullable=True),
        sa.Column("unit_price", sa.Numeric(15, 4), nullable=True),
        sa.Column("amount", sa.Numeric(15, 2), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "approval_rules",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("min_amount", sa.Numeric(15, 2), nullable=True),
        sa.Column("max_amount", sa.Numeric(15, 2), nullable=True),
        sa.Column("requires_po", sa.Boolean(), nullable=True),
        sa.Column("approver_role", sa.String(50), nullable=False),
        sa.Column("step_order", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("company_code", sa.String(20), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "approvals",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("invoice_id", sa.Integer(), sa.ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False),
        sa.Column("approver_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("step_order", sa.Integer(), nullable=False, server_default="1"),
        sa.Column(
            "status",
            sa.Enum("PENDING", "APPROVED", "REJECTED", "ESCALATED", "SKIPPED", name="approvalstatus"),
            nullable=False,
            server_default="PENDING",
        ),
        sa.Column("comments", sa.Text(), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_approvals_invoice_id", "approvals", ["invoice_id"])


def downgrade() -> None:
    op.drop_table("approvals")
    op.drop_table("approval_rules")
    op.drop_table("receipt_line_items")
    op.drop_table("receipts")
    op.drop_table("line_items")
    op.drop_table("invoices")
    op.drop_table("po_line_items")
    op.drop_table("purchase_orders")
    op.drop_table("documents")
    op.drop_table("gl_codes")
    op.drop_table("vendor_contacts")
    op.drop_table("vendors")
    op.drop_table("users")
    op.execute("DROP TYPE IF EXISTS approvalstatus")
    op.execute("DROP TYPE IF EXISTS invoicestatus")
    op.execute("DROP TYPE IF EXISTS invoicesourcechannel")
    op.execute("DROP TYPE IF EXISTS postatus")
    op.execute("DROP TYPE IF EXISTS vendorstatus")
    op.execute("DROP TYPE IF EXISTS userrole")
