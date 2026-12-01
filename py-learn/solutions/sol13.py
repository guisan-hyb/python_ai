"""练习 13 参考答案。

运行：uv run pytest solutions/sol13.py -v
"""

from __future__ import annotations

from typing import Any

from agent.llm import LLM, Reply, ToolCall
from agent.loop import SYSTEM_PROMPT, run_conversation
from agent.tools import TOOL_REGISTRY, Tool


def tool_names(registry: dict[str, Tool] | None = None) -> list[str]:
    tools = TOOL_REGISTRY if registry is None else registry
    return sorted(tools)


def tool_result_for(messages: list[dict[str, Any]], call_id: str) -> str | None:
    for message in messages:
        if message.get("role") == "tool" and message.get("tool_call_id") == call_id:
            return str(message.get("content", ""))
    return None


def orphan_tool_ids(messages: list[dict[str, Any]]) -> list[str]:
    declared = {
        call["id"]
        for message in messages
        for call in message.get("tool_calls") or []
        if "id" in call
    }
    return [
        str(message["tool_call_id"])
        for message in messages
        if message.get("role") == "tool" and str(message.get("tool_call_id")) not in declared
    ]


def run(
    task: str,
    llm: LLM | None = None,
    max_steps: int = 6,
    registry: dict[str, Tool] | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    from agent.llm import MockLLM

    model = MockLLM() if llm is None else llm
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": task},
    ]
    answer, _ = run_conversation(messages, model, max_steps=max_steps, registry=registry)
    return answer, messages


def summarize(messages: list[dict[str, Any]]) -> dict[str, int]:
    stats = {"user": 0, "assistant": 0, "tool": 0, "tool_calls": 0}
    for message in messages:
        role = str(message.get("role"))
        if role in stats:
            stats[role] += 1
        stats["tool_calls"] += len(message.get("tool_calls") or [])
    return stats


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
