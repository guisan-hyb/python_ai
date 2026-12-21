"""练习 09 答案：APIRouter。"""

from fastapi import APIRouter, FastAPI

app = FastAPI(title="练习 09")

admin_router = APIRouter(prefix="/admin", tags=["admin"])


@admin_router.get("/stats")
def stats() -> dict[str, int]:
    return {"users": 1}


@admin_router.get("/profile")
def profile() -> dict[str, str]:
    return {"name": "练习用户"}


app.include_router(admin_router)


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)
    assert client.get("/stats").status_code == 404
    assert client.get("/admin/stats").json() == {"users": 1}
    assert client.get("/admin/profile").json() == {"name": "练习用户"}
    print("练习 09 通过")
