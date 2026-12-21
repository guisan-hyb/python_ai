"""练习 06：响应模型。

目标：
    1. 请求模型和响应模型分开。
    2. 用 response_model 过滤字段。

验收：
    POST /register {"username":"abc","password":"123456"}
        -> {"username":"abc"}
        -> 响应里不能出现 password
"""

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="练习 06")

# TODO 1: 定义 RegisterIn，包含 username、password
# TODO 2: 定义 RegisterOut，只包含 username
# TODO 3: POST /register 使用 response_model=RegisterOut

class RegisterIn(BaseModel):
    username: str = Field(min_length=3)
    password: str = Field(min_length=6)

class RegisterOut(BaseModel):
    username: str

@app.post('/register', response_model=RegisterOut)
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
