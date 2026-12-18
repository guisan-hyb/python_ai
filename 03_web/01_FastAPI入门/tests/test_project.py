"""覆盖 app_project：注册、登录、JWT、归属校验与分层 CRUD。"""

import pytest
from app.db.models import Base
from app.db.session import engine
from app.main import app as project_app
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    with TestClient(project_app) as test_client:
        yield test_client


def login(client: TestClient, username: str, password: str) -> dict[str, str]:
    response = client.post(
        "/auth/token",
        data={"username": username, "password": password},
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_health(client: TestClient) -> None:
    assert client.get("/health").json()["status"] == "ok"


def test_register_login_and_me(client: TestClient) -> None:
    created = client.post(
        "/auth/register",
        json={"username": "alice", "password": "alice123456"},
    )
    assert created.status_code == 201
    assert created.json()["username"] == "alice"

    duplicate = client.post(
        "/auth/register",
        json={"username": "alice", "password": "another123"},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"] == "username_exists"

    headers = login(client, "alice", "alice123456")
    assert client.get("/auth/me", headers=headers).json()["username"] == "alice"
    assert client.get("/auth/me").status_code == 401
    bad_login = client.post("/auth/token", data={"username": "alice", "password": "bad"})
    assert bad_login.status_code == 401


def test_login_seeded_demo_user(client: TestClient) -> None:
    headers = login(client, "demo", "demo123456")
    assert client.get("/auth/me", headers=headers).json()["username"] == "demo"


def test_items_require_auth_and_owner(client: TestClient) -> None:
    assert client.post("/items", json={"name": "键盘", "price_cents": 100}).status_code == 401

    alice = login(client, "demo", "demo123456")
    created = client.post(
        "/items",
        json={"name": "键盘", "price_cents": 19900},
        headers=alice,
    )
    assert created.status_code == 201
    item_id = created.json()["id"]

    assert client.get("/items").json()["total"] == 1
    assert client.get(f"/items/{item_id}").json()["name"] == "键盘"

    patched = client.patch(
        f"/items/{item_id}",
        json={"price_cents": 18800},
        headers=alice,
    )
    assert patched.json()["price_cents"] == 18800


def test_cannot_modify_others_item(client: TestClient) -> None:
    bob = client.post(
        "/auth/register",
        json={"username": "bob", "password": "bob123456"},
    )
    assert bob.status_code == 201
    bob_headers = login(client, "bob", "bob123456")
    item = client.post(
        "/items",
        json={"name": "Bob 的鼠标", "price_cents": 9900},
        headers=bob_headers,
    ).json()

    demo_headers = login(client, "demo", "demo123456")
    forbidden = client.patch(
        f"/items/{item['id']}",
        json={"price_cents": 1},
        headers=demo_headers,
    )
    assert forbidden.status_code == 403
    assert forbidden.json()["error"] == "forbidden"


def test_delete_item(client: TestClient) -> None:
    headers = login(client, "demo", "demo123456")
    item = client.post(
        "/items",
        json={"name": "临时商品", "price_cents": 100},
        headers=headers,
    ).json()

    assert client.delete(f"/items/{item['id']}", headers=headers).status_code == 204
    assert client.get(f"/items/{item['id']}").status_code == 404
