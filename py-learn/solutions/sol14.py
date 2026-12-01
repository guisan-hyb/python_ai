"""练习 14 参考答案。

运行：uv run pytest solutions/sol14.py -v
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from agent.llm import LLM, MockLLM, Reply, ToolCall
from agent.tools import Tool, execute_tool


def with_retry(inner: LLM, retries: int = 2) -> LLM:
    class _Retrying:
        def chat(
            self,
            messages: list[dict[str, Any]],
            tools: list[dict[str, Any]] | None = None,
        ) -> Reply:
            last: BaseException | None = None
            for _ in range(retries + 1):
                try:
                    return inner.chat(messages, tools)
                except Exception as exc:
                    last = exc
            assert last is not None
            raise last

    return _Retrying()


def call_with_timeout(
    inner: LLM,
    timeout: float,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]] | None = None,
) -> Reply:
    pool = ThreadPoolExecutor(max_workers=1)
    future = pool.submit(inner.chat, messages, tools)
    try:
        return future.result(timeout=timeout)
    finally:
        pool.shutdown(wait=False)


def classify_error(exc: BaseException) -> str:
    if isinstance(exc, TimeoutError):
        return "timeout"
    if isinstance(exc, OSError):
        return "network"
    if isinstance(exc, ValueError | KeyError | TypeError):
        return "bad-input"
    return "unknown"


def safe_tool(
    name: str,
    arguments: dict[str, Any],
    registry: dict[str, Tool] | None = None,
) -> str:
    try:
        return execute_tool(name, arguments, registry)
    except Exception as exc:
        return f"错误：{type(exc).__name__}: {exc}"


class FlakyLLM:
    """前 failures 次抛 ConnectionError，之后转给内层。"""

    def __init__(self, inner: LLM, failures: int = 2) -> None:
        self.inner = inner
        self.remaining = failures
        self.calls = 0

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> Reply:
        self.calls += 1
        if self.remaining > 0:
            self.remaining -= 1
            raise ConnectionError("模拟网络抖动")
        return self.inner.chat(messages, tools)


class SlowLLM:
    """每次调用都睡 delay 秒。"""

    def __init__(self, delay: float) -> None:
        self.delay = delay

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> Reply:
        time.sleep(self.delay)
        return Reply(content="终于好了")


def test_with_retry_succeeds_eventually() -> None:
    flaky = FlakyLLM(MockLLM(), failures=2)
    llm = with_retry(flaky, retries=2)
    reply = llm.chat([{"role": "user", "content": "北京天气怎么样？"}])
    assert reply.tool_calls
    assert flaky.calls == 3


def test_with_retry_raises_after_exhausted() -> None:
    flaky = FlakyLLM(MockLLM(), failures=5)
    llm = with_retry(flaky, retries=1)
    try:
        llm.chat([{"role": "user", "content": "hi"}])
    except ConnectionError:
        pass
    else:
        raise AssertionError("应当抛出最后一次的 ConnectionError")
    assert flaky.calls == 2


def test_call_with_timeout_ok() -> None:
    reply = call_with_timeout(MockLLM(), timeout=2.0, messages=[{"role": "user", "content": "hi"}])
    assert isinstance(reply, Reply)


def test_call_with_timeout_raises() -> None:
    try:
        call_with_timeout(SlowLLM(0.3), timeout=0.05, messages=[])
    except TimeoutError:
        pass
    else:
        raise AssertionError("应当抛出 TimeoutError")


def test_classify_error() -> None:
    assert classify_error(TimeoutError()) == "timeout"
    assert classify_error(ConnectionError()) == "network"
    assert classify_error(ValueError()) == "bad-input"
    assert classify_error(RuntimeError()) == "unknown"


def test_safe_tool_success() -> None:
    assert safe_tool("calculator", {"expression": "1+1"}) == "1+1 = 2"


def test_safe_tool_missing() -> None:
    result = safe_tool("not_exist", {})
    assert result.startswith("错误：")


def test_safe_tool_exception() -> None:
    result = safe_tool("calculator", {"expression": "1/0"})
    assert result.startswith("错误：")
    assert "ZeroDivisionError" in result


def test_flaky_tool_call_works_with_protocol() -> None:
    llm: LLM = with_retry(FlakyLLM(MockLLM(), failures=1), retries=1)
    reply = llm.chat([{"role": "user", "content": "帮我算 1+1"}])
    assert isinstance(reply.tool_calls[0], ToolCall)
