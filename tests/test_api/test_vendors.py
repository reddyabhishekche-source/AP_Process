import pytest


@pytest.mark.asyncio
async def test_create_and_get_vendor(client, clerk_token):
    response = await client.post(
        "/api/v1/vendors",
        json={
            "legal_name": "Acme Corp",
            "tax_id": "12-3456789",
            "currency": "USD",
            "contacts": [{"name": "John Doe", "email": "john@acme.com", "is_primary": True}],
        },
        headers={"Authorization": f"Bearer {clerk_token}"},
    )
    assert response.status_code == 200
    vendor = response.json()
    assert vendor["legal_name"] == "Acme Corp"
    assert len(vendor["contacts"]) == 1

    # Fetch by ID
    get_resp = await client.get(
        f"/api/v1/vendors/{vendor['id']}",
        headers={"Authorization": f"Bearer {clerk_token}"},
    )
    assert get_resp.status_code == 200
    assert get_resp.json()["tax_id"] == "12-3456789"


@pytest.mark.asyncio
async def test_list_vendors_search(client, clerk_token):
    await client.post(
        "/api/v1/vendors",
        json={"legal_name": "Searchable Supplier Ltd", "currency": "USD"},
        headers={"Authorization": f"Bearer {clerk_token}"},
    )
    response = await client.get(
        "/api/v1/vendors?search=Searchable",
        headers={"Authorization": f"Bearer {clerk_token}"},
    )
    assert response.status_code == 200
    assert response.json()["total"] >= 1
