import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_validate_valid_code(client: AsyncClient):
    resp = await client.post("/code/validate", json={"code": "a = 5\nprint(a)"})
    assert resp.status_code == 200
    assert resp.json()["valid"] is True


async def test_validate_invalid_code(client: AsyncClient):
    resp = await client.post("/code/validate", json={"code": "a = 5\nprint(a"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["valid"] is False
    assert "error" in data


async def test_analyze_unauthorized(client: AsyncClient):
    resp = await client.post("/code/analyze", json={"code": "a = 5", "ai_mode": False})
    assert resp.status_code == 401


async def test_analyze_authorized(client: AsyncClient, auth_token: str):
    code = "a = 5\nb = a * 2\nprint(b)"
    resp = await client.post(
        "/code/analyze",
        json={"code": code, "ai_mode": False},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["complexity"] == "O(1)"
    assert len(data["steps"]) == 3
    assert data["steps"][0]["line"] == 1
    assert data["steps"][2]["output"] == "10"


async def test_analyze_with_loop(client: AsyncClient, auth_token: str):
    code = "for i in range(2):\n    print(i)"
    resp = await client.post(
        "/code/analyze",
        json={"code": code, "ai_mode": False},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["complexity"] == "O(n)"
    steps = data["steps"]
    assert len(steps) == 4  # (Loop entry, print) * 2


async def test_get_user_analyses(client: AsyncClient, auth_token: str):
    # Ensure there's history
    code = "print('history test')"
    await client.post(
        "/code/analyze",
        json={"code": code, "ai_mode": False},
        headers={"Authorization": f"Bearer {auth_token}"}
    )

    resp = await client.get("/code/analyses", headers={"Authorization": f"Bearer {auth_token}"})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1
    assert data[0]["code"] == code
    assert data[0]["language"] == "python"
