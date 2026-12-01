"""练习 14：错误恢复——重试、超时、错误分类、工具兜底。

用 MockLLM 和本地假模型，不联网。补完实现后运行：
    uv run pytest exercises/ex14.py -v

参考答案：solutions/sol14.py
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor  # noqa: F401  # 实现 call_with_timeout 会用到
from typing import Any

from agent.llm import LLM, MockLLM, Reply, ToolCall
from agent.tools import Tool


def with_retry(inner: LLM, retries: int = 2) -> LLM:
    """给任意 LLM 套一层重试，返回一个同样有 chat() 的对象。

    要求：
    - 总共最多尝试 retries + 1 次
    - 任意异常都要接住，继续下一次
    - 全部失败时抛出最后一次的异常（不要吞掉）
    """
    raise NotImplementedError("TODO")


def call_with_timeout(
    inner: LLM,
    timeout: float,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]] | None = None,
) -> Reply:
    """在 timeout 秒内拿到结果，否则抛 TimeoutError。

    用 ThreadPoolExecutor 实现；注意 finally 里必须 shutdown(wait=False)，
    否则超时后仍会卡住等线程跑完。
    """
    raise NotImplementedError("TODO")


def classify_error(exc: BaseException) -> str:
    """把异常归类成可上报的短标签。

    规则（按顺序判断）：
    - TimeoutError -> "timeout"
    - OSError（含 ConnectionError）-> "network"
    - ValueError / KeyError / TypeError -> "bad-input"
    - 其他 -> "unknown"
    """
    raise NotImplementedError("TODO")


def safe_tool(
    name: str,
    arguments: dict[str, Any],
    registry: dict[str, Tool] | None = None,
) -> str:
    """工具执行兜底：不存在、抛异常都转成字符串，绝不向上抛。

    返回格式统一为 "错误：<类型>: <信息>"。
    成功时直接返回工具结果。
    """
    raise NotImplementedError("TODO")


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
