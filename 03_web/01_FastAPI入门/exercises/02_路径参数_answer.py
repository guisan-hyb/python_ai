"""练习 02 答案：路径参数。"""

from fastapi import FastAPI

app = FastAPI(title="练习 02")


@app.get("/double/{number}")
def double(number: int) -> dict[str, int]:
    return {"number": number, "result": number * 2}


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)
    ok = client.get("/double/5")
    assert ok.status_code == 200
    assert ok.json() == {"number": 5, "result": 10}

    bad = client.get("/double/abc")
    assert bad.status_code == 422
    print("练习 02 通过")
