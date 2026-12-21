"""练习 02：路径参数。

目标：
    1. 从 URL 路径里取出参数。
    2. 用类型标注让 FastAPI 自动转换。

验收：
    GET /double/5  -> {"number": 5, "result": 10}
    GET /double/abc -> 422
"""

from fastapi import FastAPI

app = FastAPI(title="练习 02")

# TODO 1: 注册 GET /double/{number}，number 是 int
# TODO 2: 返回 {"number": number, "result": number * 2}

'''
路径参数从 URL 里读出来默认是字符串，FastAPI 靠函数参数的类型标注决定要不要转换和校验
返回值的类型标注可以省略，但参数的类型标注决定了校验和转换，不能省
'''

@app.get('/double/{number}')
def double(number: int):
    return {'number':number, 'result': number*2}


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)
    ok = client.get("/double/5")
    assert ok.status_code == 200
    assert ok.json() == {"number": 5, "result": 10}

    bad = client.get("/double/abc")
    assert bad.status_code == 422
    print("练习 02 通过")
