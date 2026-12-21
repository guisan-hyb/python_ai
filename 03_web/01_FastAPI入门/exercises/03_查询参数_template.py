"""练习 03：查询参数。

目标：
    1. 使用查询参数。
    2. 给参数设置默认值。
    3. 区分“可选参数”和“必填参数”。

验收：
    GET /welcome
        -> {"message": "你好，同学"}
    GET /welcome?name=张三&age=18
        -> {"message": "你好，张三", "age": 18}
"""

from fastapi import FastAPI

app = FastAPI(title="练习 03")

# TODO 1: 注册 GET /welcome
# TODO 2: name 默认 "同学"，age 可选
# TODO 3: age 有值时，响应里加 "age": age
@app.get('/welcome')
def welcome(name: str = '同学', age: int | None = None) -> dict[str, object]:
    data: dict[str, object] = {'message': f"你好，{name}"}
    if age is not None:
        data['age'] = age
    return data



if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)

    default_response = client.get("/welcome")
    assert default_response.json() == {"message": "你好，同学"}

    named_response = client.get("/welcome", params={"name": "张三", "age": 18})
    assert named_response.json() == {"message": "你好，张三", "age": 18}
    print("练习 03 通过")
