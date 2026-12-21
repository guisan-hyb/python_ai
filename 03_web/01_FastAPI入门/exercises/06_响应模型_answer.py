"""练习 06 答案：响应模型。"""

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="练习 06")


class RegisterIn(BaseModel):
    username: str = Field(min_length=3)
    password: str = Field(min_length=6)


class RegisterOut(BaseModel):
    username: str


@app.post("/register", response_model=RegisterOut)
def register(data: RegisterIn) -> RegisterOut:
    return RegisterOut(username=data.username)


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)
    response = client.post(
        "/register",
        json={"username": "abc", "password": "123456"},
    )
    assert response.status_code == 200
    assert response.json() == {"username": "abc"}
    assert "password" not in response.json()
    print("练习 06 通过")
