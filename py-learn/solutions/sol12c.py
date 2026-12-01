"""练习 12c 参考答案。

运行：uv run pytest solutions/sol12c.py -v
"""

from __future__ import annotations

import json
from typing import Any


def parse_tool_calls(message: dict[str, Any]) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []
    for index, raw in enumerate(message.get("tool_calls") or []):
        function = raw.get("function") or {}
        arguments = function.get("arguments")
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError:
                arguments = {}
        if not isinstance(arguments, dict):
            arguments = {}
        calls.append(
            {
                "id": raw.get("id") or f"call_{index}",
                "name": function.get("name", ""),
                "arguments": arguments,
            }
        )
    return calls


def to_tool_message(call: dict[str, Any], result: str) -> dict[str, Any]:
    return {
        "role": "tool",
        "tool_call_id": call["id"],
        "name": call["name"],
        "content": result,
    }


def drop_unknown_fields(
    arguments: dict[str, Any],
    schema: dict[str, Any],
) -> dict[str, Any]:
    allowed = schema.get("properties") or {}
    return {key: value for key, value in arguments.items() if key in allowed}


_TYPES: dict[str, tuple[type, ...]] = {
    "string": (str,),
    "integer": (int,),
    "number": (int, float),
    "boolean": (bool,),
    "array": (list,),
    "object": (dict,),
}


def validate_arguments(
    schema: dict[str, Any],
    arguments: dict[str, Any],
) -> str | None:
    for key in schema.get("required") or []:
        if key not in arguments:
            return f"缺少必填参数 {key}"

    properties = schema.get("properties") or {}
    for key, value in arguments.items():
        expected = (properties.get(key) or {}).get("type")
        if expected is None:
            continue
        allowed = _TYPES.get(expected)
        if allowed is None:
            continue
        if expected == "integer" and isinstance(value, bool):
            return f"{key} 应为 integer，实际是 bool"
        if not isinstance(value, allowed):
            return f"{key} 应为 {expected}，实际是 {type(value).__name__}"
    return None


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
