"""练习 12d：依赖包最小的「能自己写出来」版本。

不联网。补完实现后运行：
    uv run pytest exercises/ex12d.py -v

参考答案：solutions/sol12d.py
"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def validate_chat(payload: dict[str, Any]) -> tuple[bool, str | None]:
    """用 pydantic 校验聊天请求。

    规则：message 是 1~2000 字符的字符串，temperature 是 0~2 的数字（默认 0.2）。
    返回 (是否通过, 第一个错误的字段名或信息)；通过时第二项为 None。
    """
    raise NotImplementedError("TODO")


def api_health() -> dict[str, Any]:
    """用 fastapi 的 TestClient 调 api.main 的 /health，返回 JSON。"""
    raise NotImplementedError("TODO")


def fake_get(path: str) -> dict[str, Any]:
    """用 httpx.MockTransport 伪造一个服务。

    服务行为：任何 GET 都返回 200，body 为 {"echo": <请求路径>}。
    返回解析后的 JSON。
    """
    raise NotImplementedError("TODO")


def top_gadget(rows: list[dict[str, Any]], metric: str = "impressions") -> str:
    """rows 形如 [{"gadget": "A", "impressions": 10}, ...]。

    用 pandas 按 gadget 求和，返回 metric 最大的挂件名。
    """
    raise NotImplementedError("TODO")


def save_plot(path: Path) -> int:
    """用 matplotlib（Agg 后端）画一条简单的折线并保存，返回文件字节数。

    x 用 [1, 2, 3]，y 用 [2, 4, 3]；保存后必须 plt.close(figure)。
    """
    raise NotImplementedError("TODO")


def test_validate_chat_ok() -> None:
    ok, error = validate_chat({"message": "你好"})
    assert ok is True
    assert error is None


def test_validate_chat_rejects_empty() -> None:
    ok, error = validate_chat({"message": ""})
    assert ok is False
    assert error is not None
    assert "message" in error


def test_validate_chat_rejects_hot_temperature() -> None:
    ok, error = validate_chat({"message": "你好", "temperature": 9})
    assert ok is False
    assert error is not None
    assert "temperature" in error


def test_api_health() -> None:
    assert api_health() == {"status": "ok"}


def test_fake_get() -> None:
    assert fake_get("/ping") == {"echo": "/ping"}


def test_top_gadget() -> None:
    rows = [
        {"gadget": "A", "impressions": 10},
        {"gadget": "B", "impressions": 30},
        {"gadget": "B", "impressions": 5},
        {"gadget": "A", "impressions": 20},
    ]
    assert top_gadget(rows) == "B"


def test_save_plot(tmp_path: Path) -> None:
    target = tmp_path / "line.png"
    size = save_plot(target)
    assert target.exists()
    assert size == target.stat().st_size
    assert size > 0
