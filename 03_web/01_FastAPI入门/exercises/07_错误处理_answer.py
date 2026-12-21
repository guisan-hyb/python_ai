"""练习 07 答案：错误处理。"""

from fastapi import FastAPI, HTTPException

app = FastAPI(title="练习 07")

items = {1: "键盘", 2: "鼠标"}


@app.get("/items/{item_id}")
def get_item(item_id: int) -> dict[str, object]:
    if item_id not in items:
        raise HTTPException(status_code=404, detail="商品不存在")
    return {"id": item_id, "name": items[item_id]}


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)
    ok = client.get("/items/1")
    assert ok.status_code == 200
    assert ok.json() == {"id": 1, "name": "键盘"}

    missing = client.get("/items/999")
    assert missing.status_code == 404
    assert missing.json() == {"detail": "商品不存在"}
    print("练习 07 通过")
