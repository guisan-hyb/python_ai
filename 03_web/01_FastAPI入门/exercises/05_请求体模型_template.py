"""练习 05：Pydantic 请求体。

目标：
    1. 定义 BaseModel。
    2. 用 POST 接收 JSON 请求体。
    3. 用 Field 做字段校验。

验收：
    POST /users {"username":"huoyibo","age":20} -> 200
    POST /users {"username":"ab","age":20}      -> 422
    POST /users {"username":"abc","age":200}    -> 422
"""

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="练习 05")

# TODO 1: 定义 UserCreate
#   username: 长度至少 3
#   age: 0 <= age <= 120
class UserCreate(BaseModel):
    username: str = Field(min_length=3)
    age: int = Field(ge=0, le=120)

# TODO 2: 注册 POST /users，参数类型是 UserCreate
# TODO 3: 返回 {"username": ..., "age": ...}
@app.post('/users')
def create_user(user: UserCreate) -> dict[str, object]:
    return {'username': user.username, 'age': user.age}


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)
    ok = client.post("/users", json={"username": "huoyibo", "age": 20})
    assert ok.status_code == 200
    assert ok.json() == {"username": "huoyibo", "age": 20}

    assert client.post("/users", json={"username": "ab", "age": 20}).status_code == 422
    assert client.post("/users", json={"username": "abc", "age": 200}).status_code == 422
    print("练习 05 通过")
