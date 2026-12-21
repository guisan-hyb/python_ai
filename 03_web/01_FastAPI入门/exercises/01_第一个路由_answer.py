"""练习 01 答案：第一个路由。"""

from fastapi import FastAPI

app = FastAPI(title="练习 01")


@app.get("/ping")
def ping() -> dict[str, bool]:
    return {"pong": True}


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)
    response = client.get("/ping")
    assert response.status_code == 200
    assert response.json() == {"pong": True}
    print("练习 01 通过")
