"""练习 10 答案：同步与异步。"""

import asyncio
import time

from fastapi import FastAPI

app = FastAPI(title="练习 10")


@app.get("/async")
async def async_route() -> dict[str, str]:
    await asyncio.sleep(0.01)
    return {"mode": "async"}


@app.get("/sync")
def sync_route() -> dict[str, str]:
    time.sleep(0.01)
    return {"mode": "sync"}


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)
    assert client.get("/async").json() == {"mode": "async"}
    assert client.get("/sync").json() == {"mode": "sync"}
    print("练习 10 通过")
