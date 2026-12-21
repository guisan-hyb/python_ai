"""练习 08：依赖注入。

目标：
    1. 写一个依赖函数读取请求头。
    2. 用 Depends 把依赖注入到路由。
    3. 依赖失败时返回 401。

验收：
    不带 X-Token        -> 401
    X-Token: wrong      -> 401
    X-Token: abc123     -> {"user": "练习用户", "token": "abc123"}
"""

from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException

app = FastAPI(title="练习 08")

# TODO 1: 定义 get_token
#   读取请求头 x-token，不是 "abc123" 就抛 401
def get_token(x_token: Annotated[str | None, Header()] = None) -> str:
    if x_token != 'abc123':
        raise HTTPException(status_code=401, detail='token 无效')
    return x_token

# TODO 2: 注册 GET /me
# TODO 3: 使用 Depends(get_token)，把 token 注入进来
@app.get('/me')
def me(token: Annotated[str, Depends(get_token)]) -> dict[str, str]:
    return {'user': '练习用户', 'token': 'abc123'}


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)
    assert client.get("/me").status_code == 401
    assert client.get("/me", headers={"X-Token": "wrong"}).status_code == 401

    ok = client.get("/me", headers={"X-Token": "abc123"})
    assert ok.status_code == 200
    assert ok.json() == {"user": "练习用户", "token": "abc123"}
    print("练习 08 通过")
