"""练习 12d 参考答案。

运行：uv run pytest solutions/sol12d.py -v
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx
import pandas as pd
from pydantic import BaseModel, Field, ValidationError


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    temperature: float = Field(default=0.2, ge=0, le=2)


def validate_chat(payload: dict[str, Any]) -> tuple[bool, str | None]:
    try:
        ChatRequest(**payload)
    except ValidationError as exc:
        first = exc.errors()[0]
        return False, f"{first['loc'][0]}: {first['msg']}"
    return True, None


def api_health() -> dict[str, Any]:
    from fastapi.testclient import TestClient

    from api.main import app

    return TestClient(app).get("/health").json()


def fake_get(path: str) -> dict[str, Any]:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"echo": request.url.path})

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="https://example.test",
    ) as client:
        return client.get(path).json()


def top_gadget(rows: list[dict[str, Any]], metric: str = "impressions") -> str:
    frame = pd.DataFrame(rows)
    totals = frame.groupby("gadget")[metric].sum()
    return str(totals.idxmax())


def save_plot(path: Path) -> int:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(figsize=(4, 2))
    axes.plot([1, 2, 3], [2, 4, 3], marker="o")
    figure.tight_layout()
    figure.savefig(path, dpi=100)
    plt.close(figure)
    return path.stat().st_size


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
