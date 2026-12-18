"""覆盖 01~07 的核心示例。"""

import importlib

from fastapi.testclient import TestClient


def make_client(module_name: str, **kwargs) -> TestClient:
    module = importlib.import_module(module_name)
    return TestClient(module.app, **kwargs)


def test_hello_and_openapi() -> None:
    client = make_client("01_hello")
    assert client.get("/").json() == {"message": "Hello, FastAPI!"}
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/hello/张三").json() == {"message": "Hello, 张三!"}
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").json()["info"]["title"] == "Hello FastAPI"


def test_path_and_query_params() -> None:
    client = make_client("02_params")

    assert client.get("/items/5", params={"q": "键盘"}).json() == {
        "item_id": 5,
        "q": "键盘",
    }
    assert client.get("/items/0").status_code == 422
    assert client.get("/items/abc").status_code == 422
    assert client.get("/items/", params={"limit": 100}).status_code == 422

    listing = client.get(
        "/items/",
        params={"skip": 5, "limit": 10, "item_type": "book", "tags": ["a", "b"]},
    ).json()
    assert listing == {
        "skip": 5,
        "limit": 10,
        "item_type": "book",
        "tags": ["a", "b"],
    }
    assert client.get("/items/", params={"item_type": "unknown"}).status_code == 422
    assert client.get("/files/a/b/c.txt").json() == {"file_path": "a/b/c.txt"}


def test_pydantic_validation_and_crud() -> None:
    module = importlib.import_module("03_pydantic")
    module.items.clear()
    module.next_id = 1
    client = TestClient(module.app)

    created = client.post(
        "/items",
        json={"name": "  机械键盘  ", "price_cents": 19900, "tags": ["外设"]},
    )
    assert created.status_code == 201
    assert created.headers["Location"] == "/items/1"
    assert created.json()["name"] == "机械键盘"

    assert client.post("/items", json={"name": "   ", "price_cents": 100}).status_code == 422
    assert client.post("/items", json={"name": "鼠标", "price_cents": 0}).status_code == 422
    assert (
        client.post(
            "/items",
            json={"name": "鼠标", "price_cents": 100, "unknown": 1},
        ).status_code
        == 422
    )
    assert client.get("/items/999").status_code == 404

    patched = client.patch("/items/1", json={"price_cents": 18800})
    assert patched.json()["name"] == "机械键盘"
    assert patched.json()["price_cents"] == 18800

    assert client.delete("/items/1").status_code == 204
    assert client.get("/items/1").status_code == 404


def test_dependencies_and_override() -> None:
    module = importlib.import_module("04_dependencies")
    client = TestClient(module.app)

    assert client.get("/public").status_code == 200
    assert client.get("/me").status_code == 401
    assert client.get("/me", headers={"X-Token": "secret"}).json()["name"] == "huoyibo"
    assert client.get("/admin/stats").status_code == 401
    assert client.get("/admin/stats", headers={"X-Token": "secret"}).json()["items"] == 3
    assert client.get("/shared").json() == {"same_instance": True}
    assert client.get("/users", params={"skip": 2, "limit": 5}).json() == {
        "skip": 2,
        "limit": 5,
    }

    module.app.dependency_overrides[module.get_current_user] = lambda: {"name": "mock"}
    try:
        assert client.get("/me").json() == {"name": "mock"}
    finally:
        module.app.dependency_overrides.clear()


def test_error_handlers() -> None:
    client = make_client("05_errors")
    assert client.get("/items/5").json() == {"item_id": 5}

    missing = client.get("/items/999")
    assert missing.status_code == 404
    assert missing.json() == {"error": "item_not_found", "item_id": 999}

    invalid = client.get("/items/0")
    assert invalid.status_code == 422
    body = invalid.json()
    assert body["error"] == "invalid_request"
    assert body["detail"][0]["field"].startswith("path")

    crash = TestClient(importlib.import_module("05_errors").app, raise_server_exceptions=False)
    assert crash.get("/boom").status_code == 500


def test_async_routes() -> None:
    client = make_client("06_async")
    assert client.get("/async").json()["mode"] == "async"
    assert client.get("/sync").json()["mode"] == "sync-in-threadpool"
    assert client.get("/threadpool").status_code == 200


def test_templates_static_redirect_and_custom_json() -> None:
    client = make_client("07_responses")

    page = client.get("/page")
    assert page.status_code == 200
    assert "FastAPI 模板页" in page.text
    assert "Pydantic 模型" in page.text
    assert "x-process-time-ms" in page.headers

    preflight = client.options(
        "/page",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert preflight.headers["access-control-allow-origin"] == "http://localhost:5173"

    css = client.get("/static/style.css")
    assert css.status_code == 200
    assert "font-family" in css.text

    redirect = client.get("/old", follow_redirects=False)
    assert redirect.status_code == 307
    assert redirect.headers["location"] == "/page"

    assert client.get("/teapot").status_code == 418


def test_upload_stream_background_headers_cookie_and_websocket() -> None:
    module = importlib.import_module("07_responses")
    client = TestClient(module.app)

    uploaded = client.post(
        "/upload",
        files={"file": ("note.txt", b"hello", "text/plain")},
        data={"note": "学习上传"},
    ).json()
    assert uploaded == {
        "filename": "note.txt",
        "content_type": "text/plain",
        "size": 5,
        "note": "学习上传",
    }

    streamed = client.get("/stream")
    assert "data: chunk-0" in streamed.text
    assert "data: chunk-2" in streamed.text

    module.sent_messages.clear()
    assert client.post("/orders", params={"item": "键盘"}).status_code == 200
    assert client.get("/sent").json() == ["订单已创建: 键盘"]

    client.cookies.set("session", "abc123")
    who = client.get("/whoami", headers={"User-Agent": "pytest"}).json()
    assert who == {"user_agent": "pytest", "session": "abc123"}

    with client.websocket_connect("/ws") as websocket:
        websocket.send_text("你好")
        assert websocket.receive_text() == "echo: 你好"
