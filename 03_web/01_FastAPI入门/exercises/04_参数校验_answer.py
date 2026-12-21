"""练习 04 答案：查询参数校验。"""

from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI(title="练习 04")


@app.get("/gifts")
def gifts(limit: Annotated[int, Query(ge=1, le=10)] = 3) -> dict[str, int]:
    return {"limit": limit}


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)
    assert client.get("/gifts").json() == {"limit": 3}
    assert client.get("/gifts", params={"limit": 10}).json() == {"limit": 10}
    assert client.get("/gifts", params={"limit": 0}).status_code == 422
    assert client.get("/gifts", params={"limit": 11}).status_code == 422
    print("练习 04 通过")
