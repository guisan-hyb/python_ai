"""练习 13：Agent 循环——工具表、消息配对、步数兜底。

用工程里现成的 MockLLM，不联网。补完实现后运行：
    uv run pytest exercises/ex13.py -v

参考答案：solutions/sol13.py
"""

from __future__ import annotations

from typing import Any

from agent.llm import LLM, Reply, ToolCall
from agent.loop import run_conversation  # noqa: F401  # 实现 run 会用到
from agent.tools import TOOL_REGISTRY, Tool  # noqa: F401  # 实现 tool_names 会用到


def tool_names(registry: dict[str, Tool] | None = None) -> list[str]:
    """返回工具名，按字母序排列。不传 registry 就用全局的。"""
    raise NotImplementedError("TODO")


def tool_result_for(messages: list[dict[str, Any]], call_id: str) -> str | None:
    """在消息列表里找到 tool_call_id 匹配的 tool 消息，返回它的 content。"""
    raise NotImplementedError("TODO")


def orphan_tool_ids(messages: list[dict[str, Any]]) -> list[str]:
    """找出「没有对应 assistant tool_call」的 tool 消息 id。

    这类消息会让真实 API 直接报错，是裁剪历史时最容易踩的坑。
    返回按出现顺序排列的 id 列表。
    """
    raise NotImplementedError("TODO")


def run(
    task: str,
    llm: LLM | None = None,
    max_steps: int = 6,
    registry: dict[str, Tool] | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    """跑一轮 Agent，返回 (最终答案, 完整消息列表)。

    直接复用 agent.loop.run_conversation，但要求多带一条 system 消息开头。
    不传 llm 时使用 MockLLM。
    """
    raise NotImplementedError("TODO")


def summarize(messages: list[dict[str, Any]]) -> dict[str, int]:
    """统计消息构成，用于日志和调试。

    返回 {"user": n, "assistant": n, "tool": n, "tool_calls": n}，
    其中 tool_calls 是所有 assistant 消息里 tool_calls 数组长度之和。
    """
    raise NotImplementedError("TODO")


class EndlessLLM:
    """永远要求调工具，用来验证步数兜底。"""

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> Reply:
        return Reply(tool_calls=(ToolCall("calculator", {"expression": "1+1"}),))


def test_tool_names() -> None:
    assert tool_names() == ["calculator", "get_weather"]
    assert tool_names({}) == []


def test_run_returns_answer_and_messages() -> None:
    answer, messages = run("北京天气怎么样？")
    assert "晴" in answer
    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"
    assert any(message["role"] == "tool" for message in messages)


def test_run_max_steps_fallback() -> None:
    answer, messages = run("随便算点什么", EndlessLLM(), max_steps=2)
    assert "2" in answer
    assert summarize(messages)["tool_calls"] == 2


def test_tool_result_for() -> None:
    from agent.llm import MockLLM

    _, messages = run("北京天气怎么样？", MockLLM())
    call_id = next(call["id"] for message in messages for call in message.get("tool_calls") or [])
    assert tool_result_for(messages, call_id) is not None
    assert tool_result_for(messages, "call_not_exist") is None


def test_orphan_detection() -> None:
    healthy = [
        {"role": "assistant", "content": "", "tool_calls": [{"id": "a"}]},
        {"role": "tool", "tool_call_id": "a", "content": "ok"},
    ]
    broken = [
        {"role": "tool", "tool_call_id": "b", "content": "ok"},
        {"role": "assistant", "content": "", "tool_calls": [{"id": "a"}]},
        {"role": "tool", "tool_call_id": "a", "content": "ok"},
    ]
    assert orphan_tool_ids(healthy) == []
    assert orphan_tool_ids(broken) == ["b"]


def test_summarize() -> None:
    from agent.llm import MockLLM

    _, messages = run("北京天气怎么样？", MockLLM())
    stats = summarize(messages)
    assert stats["user"] == 1
    assert stats["tool"] == 1
    assert stats["tool_calls"] == 1
    assert stats["assistant"] == 2
