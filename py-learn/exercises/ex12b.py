"""练习 12b：模型层基础——token、消息序列与吞吐。

这些函数不联网，纯本地计算。补完实现后运行：
    uv run pytest exercises/ex12b.py -v

参考答案：solutions/sol12b.py
"""

from __future__ import annotations

from typing import Any


def estimate_tokens(text: str) -> int:
    """粗略估算 token 数，用来判断上下文还剩多少预算。

    规则（够用即可，真实 tokenizer 不必在这里实现）：
    - 中日韩字符：每个字符约 1 token
    - 其余字符（ASCII 字母、数字、标点、空白）：每 4 个约 1 token，向上取整
    - 空串返回 0
    """
    raise NotImplementedError("TODO")


def build_messages(system: str, turns: list[tuple[str, str]]) -> list[dict[str, str]]:
    """把 (role, content) 对拼成模型要的 messages。

    返回顺序是 [system, *turns]，role 必须原样保留。
    """
    raise NotImplementedError("TODO")


def total_tokens(messages: list[dict[str, Any]]) -> int:
    """所有消息 content 的估算 token 之和。

    content 可能是 None（纯工具调用消息），按 0 算；
    非字符串内容（比如多模态的 list）跳过，不报错。
    """
    raise NotImplementedError("TODO")


def trim_history(
    messages: list[dict[str, Any]],
    max_tokens: int,
    keep_system: bool = True,
) -> list[dict[str, Any]]:
    """按 token 预算从旧到新裁剪上下文。

    规则：
    - keep_system 为真时，第一条 role=system 的消息永远保留，且不占预算
    - 其余消息从后往前累加，超预算就停
    - 至少保留最后一条消息，即使它自己就超预算
    - 返回的顺序必须仍然是「旧 -> 新」
    """
    raise NotImplementedError("TODO")


def tokens_per_second(eval_count: int, eval_duration_ns: int) -> float:
    """把 Ollama 的 eval_count / eval_duration 换算成 token/s。

    eval_duration 的单位是纳秒；结果为 0 时返回 0.0，不要除零。
    结果保留 1 位小数。
    """
    raise NotImplementedError("TODO")


# ===== 测试：补完上面的实现后，这里应该全绿 =====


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
        {"role": "system", "content": "你是助手"},  # 4
        {"role": "assistant", "content": None, "tool_calls": [{"id": "call_1"}]},
        {"role": "tool", "tool_call_id": "call_1", "content": "ok"},  # 1
    ]
    assert total_tokens(messages) == 5


def test_trim_keeps_system_and_newest() -> None:
    messages = [
        {"role": "system", "content": "s"},  # 不占预算
        {"role": "user", "content": "aaaa" * 5},  # 5
        {"role": "assistant", "content": "bbbb"},  # 1
        {"role": "user", "content": "cccc"},  # 1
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
