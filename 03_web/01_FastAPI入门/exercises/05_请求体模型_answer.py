"""练习 05 答案：Pydantic 请求体。"""

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="练习 05")


class UserCreate(BaseModel):
    username: str = Field(min_length=3)
    age: int = Field(ge=0, le=120)


@app.post("/users")
def create_user(user: UserCreate) -> dict[str, object]:
    return {"username": user.username, "age": user.age}


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)
    ok = client.post("/users", json={"username": "huoyibo", "age": 20})
    assert ok.status_code == 200
    assert ok.json() == {"username": "huoyibo", "age": 20}

    assert client.post("/users", json={"username": "ab", "age": 20}).status_code == 422
    assert client.post("/users", json={"username": "abc", "age": 200}).status_code == 422
    print("练习 05 通过")
