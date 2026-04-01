import pytest


@pytest.mark.asyncio
async def test_create_gl_code_admin_only(client, admin_token, clerk_token):
    # Admin can create
    response = await client.post(
        "/api/v1/gl-codes",
        json={"code": "9999", "description": "Test Account", "department": "Test"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    assert response.json()["code"] == "9999"

    # AP clerk cannot create
    response = await client.post(
        "/api/v1/gl-codes",
        json={"code": "9998", "description": "Should Fail"},
        headers={"Authorization": f"Bearer {clerk_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_list_gl_codes(client, clerk_token, admin_token):
    await client.post(
        "/api/v1/gl-codes",
        json={"code": "5001", "description": "Marketing Spend"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    response = await client.get(
        "/api/v1/gl-codes",
        headers={"Authorization": f"Bearer {clerk_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1


@pytest.mark.asyncio
async def test_deactivate_gl_code(client, admin_token):
    create = await client.post(
        "/api/v1/gl-codes",
        json={"code": "5002", "description": "To Deactivate"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    gl_id = create.json()["id"]

    update = await client.patch(
        f"/api/v1/gl-codes/{gl_id}",
        json={"is_active": False},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert update.status_code == 200
    assert update.json()["is_active"] is False
