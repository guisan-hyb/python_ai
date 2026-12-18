"""FastAPI 最小应用：路由、健康检查、自动文档。

运行：
    uv run fastapi dev 03_web/01_FastAPI入门/01_hello.py

访问：
    http://127.0.0.1:8000/           -> {"message": "Hello, FastAPI!"}
    http://127.0.0.1:8000/health     -> {"status": "ok"}
    http://127.0.0.1:8000/docs       -> Swagger UI
    http://127.0.0.1:8000/openapi.json
"""

from fastapi import FastAPI

app = FastAPI(title="Hello FastAPI", version="0.1.0")


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": "Hello, FastAPI!"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/hello/{name}")
def hello(name: str) -> dict[str, str]:
    return {"message": f"Hello, {name}!"}
