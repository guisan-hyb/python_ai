"""练习 10：同步与异步。

目标：
    1. 写一个 async def 路由。
    2. 写一个普通 def 路由。
    3. 观察 async 代码要 await，普通 def 直接写同步逻辑。

验收：
    GET /async -> {"mode": "async"}
    GET /sync  -> {"mode": "sync"}
"""

import asyncio
import time

from fastapi import FastAPI

app = FastAPI(title="练习 10")

# TODO 1: 注册 GET /async，使用 async def + await asyncio.sleep(0.01)
# TODO 2: 注册 GET /sync，使用普通 def + time.sleep(0.01)

@app.get('/async')
async def async_route() -> dict[str, str]:
    await asyncio.sleep(0.01)
    return {'mode': 'async'}

@app.get('/sync')
def sync_route() -> dict[str, str]:
    time.sleep(0.01)
    return {'mode': 'sync'}


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)
    assert client.get("/async").json() == {"mode": "async"}
    assert client.get("/sync").json() == {"mode": "sync"}
    print("练习 10 通过")
