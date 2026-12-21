"""练习 08 答案：依赖注入。"""

from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException

app = FastAPI(title="练习 08")


def get_token(x_token: Annotated[str | None, Header()] = None) -> str:
    if x_token != "abc123":
        raise HTTPException(status_code=401, detail="token 无效")
    return x_token


@app.get("/me")
def me(token: Annotated[str, Depends(get_token)]) -> dict[str, str]:
    return {"user": "练习用户", "token": token}


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)
    assert client.get("/me").status_code == 401
    assert client.get("/me", headers={"X-Token": "wrong"}).status_code == 401

    ok = client.get("/me", headers={"X-Token": "abc123"})
    assert ok.status_code == 200
    assert ok.json() == {"user": "练习用户", "token": "abc123"}
    print("练习 08 通过")
