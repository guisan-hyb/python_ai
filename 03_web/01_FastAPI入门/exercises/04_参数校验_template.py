"""练习 04：查询参数校验。

目标：
    1. 用 Query 限制参数范围。
    2. 理解校验失败会返回 422。

验收：
    GET /gifts         -> {"limit": 3}
    GET /gifts?limit=10 -> {"limit": 10}
    GET /gifts?limit=0  -> 422
    GET /gifts?limit=11  -> 422
"""

from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI(title="练习 04")

# TODO 1: 注册 GET /gifts
# TODO 2: limit 默认 3，范围 1 <= limit <= 10
# TODO 3: 返回 {"limit": limit}
@app.get('/gifts')
def gifts(limit: Annotated[int, Query(ge=1, le=10)] = 3) -> dict[str, int]:
    return {'limit': limit}



if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)
    assert client.get("/gifts").json() == {"limit": 3}
    assert client.get("/gifts", params={"limit": 10}).json() == {"limit": 10}
    assert client.get("/gifts", params={"limit": 0}).status_code == 422
    assert client.get("/gifts", params={"limit": 11}).status_code == 422
    print("练习 04 通过")
