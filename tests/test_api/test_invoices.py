import pytest


@pytest.mark.asyncio
async def test_create_invoice(client, clerk_token):
    response = await client.post(
        "/api/v1/invoices",
        json={
            "invoice_number": "INV-001",
            "currency": "USD",
            "total_amount": 1000.0,
            "source_channel": "MANUAL_UPLOAD",
        },
        headers={"Authorization": f"Bearer {clerk_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["invoice_number"] == "INV-001"
    assert data["status"] == "RECEIVED"


@pytest.mark.asyncio
async def test_list_invoices(client, clerk_token):
    response = await client.get(
        "/api/v1/invoices",
        headers={"Authorization": f"Bearer {clerk_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data


@pytest.mark.asyncio
async def test_get_invoice_not_found(client, clerk_token):
    response = await client.get(
        "/api/v1/invoices/99999",
        headers={"Authorization": f"Bearer {clerk_token}"},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_invoice(client, clerk_token):
    # Create first
    create_resp = await client.post(
        "/api/v1/invoices",
        json={"invoice_number": "INV-UPD-001", "currency": "USD"},
        headers={"Authorization": f"Bearer {clerk_token}"},
    )
    invoice_id = create_resp.json()["id"]

    # Update
    response = await client.patch(
        f"/api/v1/invoices/{invoice_id}",
        json={"total_amount": 2500.0},
        headers={"Authorization": f"Bearer {clerk_token}"},
    )
    assert response.status_code == 200
    assert response.json()["total_amount"] == 2500.0


@pytest.mark.asyncio
async def test_duplicate_invoice_rejected(client, clerk_token, db):
    from app.models.vendor import Vendor
    vendor = Vendor(legal_name="Test Vendor", currency="USD")
    db.add(vendor)
    await db.flush()

    await client.post(
        "/api/v1/invoices",
        json={"invoice_number": "INV-DUP-001", "vendor_id": vendor.id, "currency": "USD"},
        headers={"Authorization": f"Bearer {clerk_token}"},
    )
    response = await client.post(
        "/api/v1/invoices",
        json={"invoice_number": "INV-DUP-001", "vendor_id": vendor.id, "currency": "USD"},
        headers={"Authorization": f"Bearer {clerk_token}"},
    )
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_requires_auth(client):
    response = await client.get("/api/v1/invoices")
    assert response.status_code == 403
