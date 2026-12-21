"""练习 01：第一个路由。

目标：
    1. 创建 FastAPI 应用。
    2. 注册一个 GET 接口。

验收：
    GET /ping 返回 {"pong": true}
"""

from fastapi import FastAPI

app = FastAPI(title="练习 01")

# TODO 1: 注册 GET /ping 路由，返回 {"pong": True}
@app.get('/ping')
def ping():
    return {'pong': True}


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)
    response = client.get("/ping")
    assert response.status_code == 200
    assert response.json() == {"pong": True}
    print("练习 01 通过")
