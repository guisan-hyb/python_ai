"""练习 12b 参考答案。

运行：uv run pytest solutions/sol12b.py -v
"""

from __future__ import annotations

from typing import Any


def _is_cjk(char: str) -> bool:
    code = ord(char)
    return (
        0x4E00 <= code <= 0x9FFF
        or 0x3400 <= code <= 0x4DBF
        or 0x3040 <= code <= 0x30FF
        or 0xAC00 <= code <= 0xD7AF
    )


def estimate_tokens(text: str) -> int:
    cjk = sum(1 for char in text if _is_cjk(char))
    other = len(text) - cjk
    return cjk + (other + 3) // 4


def build_messages(system: str, turns: list[tuple[str, str]]) -> list[dict[str, str]]:
    return [{"role": "system", "content": system}] + [
        {"role": role, "content": content} for role, content in turns
    ]


def total_tokens(messages: list[dict[str, Any]]) -> int:
    return sum(
        estimate_tokens(message["content"])
        for message in messages
        if isinstance(message.get("content"), str)
    )


def trim_history(
    messages: list[dict[str, Any]],
    max_tokens: int,
    keep_system: bool = True,
) -> list[dict[str, Any]]:
    head: list[dict[str, Any]] = []
    rest = messages
    if keep_system and messages and messages[0].get("role") == "system":
        head = [messages[0]]
        rest = messages[1:]

    kept: list[dict[str, Any]] = []
    used = 0
    for message in reversed(rest):
        cost = total_tokens([message])
        if kept and used + cost > max_tokens:
            break
        kept.append(message)
        used += cost
    kept.reverse()
    return head + kept


def tokens_per_second(eval_count: int, eval_duration_ns: int) -> float:
    if eval_duration_ns <= 0:
        return 0.0
    seconds = eval_duration_ns / 1_000_000_000
    return round(eval_count / seconds, 1)


def test_estimate_tokens() -> None:
    assert estimate_tokens("") == 0
    assert estimate_tokens("你好") == 2
    assert estimate_tokens("hello") == 2
    assert estimate_tokens("abcd") == 1
    assert estimate_tokens("北京 abc") == 3


def test_build_messages() -> None:
    turns = [("user", "你好"), ("assistant", "在的"), ("user", "今天天气")]
    result = build_messages("你是助手", turns)
    assert [message["role"] for message in result] == [
        "system",
        "user",
        "assistant",
        "user",
    ]
    assert result[0]["content"] == "你是助手"
    assert result[-1]["content"] == "今天天气"


def test_total_tokens_ignores_missing_content() -> None:
    messages = [
        {"role": "system", "content": "你是助手"},
        {"role": "assistant", "content": None, "tool_calls": [{"id": "call_1"}]},
        {"role": "tool", "tool_call_id": "call_1", "content": "ok"},
    ]
    assert total_tokens(messages) == 5


def test_trim_keeps_system_and_newest() -> None:
    messages = [
        {"role": "system", "content": "s"},
        {"role": "user", "content": "aaaa" * 5},
        {"role": "assistant", "content": "bbbb"},
        {"role": "user", "content": "cccc"},
    ]
    trimmed = trim_history(messages, max_tokens=2)
    assert trimmed[0]["role"] == "system"
    assert [message["content"] for message in trimmed[1:]] == ["bbbb", "cccc"]


def test_trim_always_keeps_last_message() -> None:
    messages = [
        {"role": "system", "content": "s"},
        {"role": "user", "content": "x" * 100},
    ]
    trimmed = trim_history(messages, max_tokens=1)
    assert len(trimmed) == 2
    assert trimmed[-1]["content"] == "x" * 100


def test_trim_without_system() -> None:
    messages = [
        {"role": "user", "content": "aaaa"},
        {"role": "assistant", "content": "bbbb"},
    ]
    trimmed = trim_history(messages, max_tokens=1, keep_system=False)
    assert trimmed == [{"role": "assistant", "content": "bbbb"}]


def test_tokens_per_second() -> None:
    assert tokens_per_second(100, 2_000_000_000) == 50.0
    assert tokens_per_second(10, 0) == 0.0
    assert tokens_per_second(3, 1_000_000_000) == 3.0
