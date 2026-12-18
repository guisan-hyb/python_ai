"""覆盖 app_db 的 SQLAlchemy CRUD 流程，使用内存库隔离。"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app_db import main as db_main
from app_db.database import get_db
from app_db.models import Base

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


db_main.app.dependency_overrides[get_db] = override_get_db


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    client = TestClient(db_main.app)
    yield client
    client.close()


def test_database_crud(client: TestClient) -> None:
    created = client.post("/items", json={"name": "机械键盘", "price_cents": 19900})
    assert created.status_code == 201
    item_id = created.json()["id"]
    assert created.json()["in_stock"] is True

    page = client.get("/items").json()
    assert page["total"] == 1
    assert page["items"][0]["name"] == "机械键盘"

    assert client.get(f"/items/{item_id}").json()["price_cents"] == 19900

    patched = client.patch(f"/items/{item_id}", json={"price_cents": 18800}).json()
    assert patched["name"] == "机械键盘"
    assert patched["price_cents"] == 18800

    assert client.delete(f"/items/{item_id}").status_code == 204
    assert client.get(f"/items/{item_id}").status_code == 404


def test_database_validation(client: TestClient) -> None:
    assert client.post("/items", json={"name": "鼠标", "price_cents": 0}).status_code == 422
    assert client.post("/items", json={"name": "", "price_cents": 100}).status_code == 422
    assert client.get("/items/999").status_code == 404
