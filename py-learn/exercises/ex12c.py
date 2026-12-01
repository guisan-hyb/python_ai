"""练习 12c：工具调用协议，解析、校验、拼消息。

不联网。补完实现后运行：
    uv run pytest exercises/ex12c.py -v

参考答案：solutions/sol12c.py
"""

from __future__ import annotations

import json  # noqa: F401  # 实现 parse_tool_calls 会用到
from typing import Any


def parse_tool_calls(message: dict[str, Any]) -> list[dict[str, Any]]:
    """把模型返回的 message 转成统一结构。

    输入形如 message["tool_calls"] = [
        {"id": "call_1", "function": {"name": "get_weather", "arguments": {"city": "北京"}}}
    ]
    输出形如 [{"id": "call_1", "name": "get_weather", "arguments": {"city": "北京"}}]

    要求：
    - arguments 可能是 dict（Ollama），也可能是 JSON 字符串（OpenAI），两种都要支持
    - 没有 tool_calls 时返回空列表
    - 缺 id 时用 call_0、call_1 这样的序号补上
    - arguments 解析失败时按空字典处理，不要让整个流程崩掉
    """
    raise NotImplementedError("TODO")


def to_tool_message(call: dict[str, Any], result: str) -> dict[str, Any]:
    """把本地执行结果包装成回灌给模型的 tool 消息。

    必须包含 role、tool_call_id、name、content 四个字段，
    其中 tool_call_id 要和 call 的 id 完全一致。
    """
    raise NotImplementedError("TODO")


def drop_unknown_fields(
    arguments: dict[str, Any],
    schema: dict[str, Any],
) -> dict[str, Any]:
    """只保留 schema 的 properties 里声明过的字段。

    模型经常多编一个 date、reason 之类字段，
    直接展开会触发 TypeError，所以先过滤。
    """
    raise NotImplementedError("TODO")


def validate_arguments(
    schema: dict[str, Any],
    arguments: dict[str, Any],
) -> str | None:
    """按最小 JSON Schema 校验，返回错误描述；通过返回 None。

    规则：
    - schema 的 required 里字段必须存在
    - properties 里声明了 type 的字段要做类型检查
    - integer 不接受 bool；number 接受 int 或 float
    - 未知字段不报错，交给 drop_unknown_fields 处理
    """
    raise NotImplementedError("TODO")


WEATHER_SCHEMA = {
    "type": "object",
    "properties": {
        "city": {"type": "string"},
        "days": {"type": "integer"},
    },
    "required": ["city"],
}


def test_parse_dict_arguments() -> None:
    message = {
        "role": "assistant",
        "content": "",
        "tool_calls": [
            {
                "id": "call_abc",
                "function": {"name": "get_weather", "arguments": {"city": "北京"}},
            }
        ],
    }
    calls = parse_tool_calls(message)
    assert calls == [{"id": "call_abc", "name": "get_weather", "arguments": {"city": "北京"}}]


def test_parse_string_arguments() -> None:
    message = {
        "tool_calls": [
            {
                "id": "call_1",
                "function": {"name": "get_weather", "arguments": '{"city": "上海"}'},
            }
        ]
    }
    assert parse_tool_calls(message)[0]["arguments"] == {"city": "上海"}


def test_parse_missing_id_and_broken_arguments() -> None:
    message = {
        "tool_calls": [
            {"function": {"name": "a", "arguments": "not json"}},
            {"function": {"name": "b", "arguments": None}},
        ]
    }
    calls = parse_tool_calls(message)
    assert [call["id"] for call in calls] == ["call_0", "call_1"]
    assert calls[0]["arguments"] == {}
    assert calls[1]["arguments"] == {}


def test_parse_no_calls() -> None:
    assert parse_tool_calls({"role": "assistant", "content": "直接回答"}) == []


def test_to_tool_message() -> None:
    call = {"id": "call_abc", "name": "get_weather", "arguments": {}}
    message = to_tool_message(call, "晴，12~23℃")
    assert message == {
        "role": "tool",
        "tool_call_id": "call_abc",
        "name": "get_weather",
        "content": "晴，12~23℃",
    }


def test_drop_unknown_fields() -> None:
    arguments = {"city": "北京", "days": 3, "reason": "想多知道一点"}
    assert drop_unknown_fields(arguments, WEATHER_SCHEMA) == {"city": "北京", "days": 3}


def test_validate_ok() -> None:
    assert validate_arguments(WEATHER_SCHEMA, {"city": "北京"}) is None
    assert validate_arguments(WEATHER_SCHEMA, {"city": "北京", "days": 2}) is None


def test_validate_missing_required() -> None:
    error = validate_arguments(WEATHER_SCHEMA, {"days": 2})
    assert error is not None
    assert "city" in error


def test_validate_wrong_type() -> None:
    error = validate_arguments(WEATHER_SCHEMA, {"city": 123})
    assert error is not None
    assert "city" in error


def test_validate_integer_rejects_bool() -> None:
    error = validate_arguments(WEATHER_SCHEMA, {"city": "北京", "days": True})
    assert error is not None
    assert "days" in error


def test_validate_number_accepts_int() -> None:
    schema = {
        "properties": {"score": {"type": "number"}},
        "required": ["score"],
    }
    assert validate_arguments(schema, {"score": 3}) is None
    assert validate_arguments(schema, {"score": 3.5}) is None
