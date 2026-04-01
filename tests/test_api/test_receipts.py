import pytest
from datetime import date


@pytest.mark.asyncio
async def test_create_and_get_receipt(client, clerk_token, db):
    from app.models.vendor import Vendor
    from app.models.purchase_order import PurchaseOrder

    vendor = Vendor(legal_name="Receipt Vendor", currency="USD")
    db.add(vendor)
    po = PurchaseOrder(po_number="PO-RCT-001", vendor_id=None, total_amount=5000.0, currency="USD")
    db.add(po)
    await db.flush()

    response = await client.post(
        "/api/v1/receipts",
        json={
            "po_id": po.id,
            "vendor_id": vendor.id,
            "receipt_number": "RCT-001",
            "received_date": str(date.today()),
            "location": "Warehouse A",
        },
        headers={"Authorization": f"Bearer {clerk_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["receipt_number"] == "RCT-001"
    assert data["location"] == "Warehouse A"

    # Fetch by ID
    get_resp = await client.get(
        f"/api/v1/receipts/{data['id']}",
        headers={"Authorization": f"Bearer {clerk_token}"},
    )
    assert get_resp.status_code == 200


@pytest.mark.asyncio
async def test_receipt_updates_po_line_quantity(client, clerk_token, db):
    from app.models.purchase_order import PurchaseOrder, POLineItem

    po = PurchaseOrder(po_number="PO-QTY-001", total_amount=1000.0, currency="USD")
    db.add(po)
    await db.flush()
    po_line = POLineItem(
        purchase_order_id=po.id,
        line_number=1,
        description="Widget",
        quantity_ordered=10.0,
        unit_price=100.0,
        amount=1000.0,
    )
    db.add(po_line)
    await db.flush()

    response = await client.post(
        "/api/v1/receipts",
        json={
            "po_id": po.id,
            "receipt_number": "RCT-QTY-001",
            "line_items": [{"po_line_item_id": po_line.id, "quantity_received": 5.0}],
        },
        headers={"Authorization": f"Bearer {clerk_token}"},
    )
    assert response.status_code == 200

    # Verify PO line quantity updated
    await db.refresh(po_line)
    assert float(po_line.quantity_received) == 5.0
