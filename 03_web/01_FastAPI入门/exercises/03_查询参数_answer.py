"""练习 03 答案：查询参数。"""

from fastapi import FastAPI

app = FastAPI(title="练习 03")


@app.get("/welcome")
def welcome(name: str = "同学", age: int | None = None) -> dict[str, object]:
    data: dict[str, object] = {"message": f"你好，{name}"}
    if age is not None:
        data["age"] = age
    return data


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)

    default_response = client.get("/welcome")
    assert default_response.json() == {"message": "你好，同学"}

    named_response = client.get("/welcome", params={"name": "张三", "age": 18})
    assert named_response.json() == {"message": "你好，张三", "age": 18}
    print("练习 03 通过")
