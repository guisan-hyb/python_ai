"""第 12c 课：提示词与工具调用协议——13 课之前必须看清的一层。

C++ 类比：这像是写一个松散的 RPC 协议。
你不是在调用函数，而是在「请求」对方按约定格式回答；
对方可能不遵守，所以每一层返回都要校验。

本课覆盖：
1. prompt 的四段结构：角色、任务、约束、输出格式
2. few-shot：一个例子胜过三段解释
3. 结构化输出：为什么要校验 + 重试，而不是相信模型
4. function calling 的原始请求/响应（不经过任何 SDK）
5. 一次完整的工具往返：4 条消息，一个都不能少
6. 四种典型失败：不调工具、参数类型错、幻觉参数、无限循环

运行：uv run python lessons/12c_prompt_and_tool_protocol.py
需要：Ollama + qwen2.5:3b；未就绪时自动降级为离线演示。
"""

from __future__ import annotations

import json
import os
from typing import Any

import httpx

MODEL = "qwen2.5:3b"
BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
TIMEOUT = 120.0

WEATHER_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "查询指定城市的天气。",
        "parameters": {
            "type": "object",
            "properties": {"city": {"type": "string", "description": "城市名，如 北京"}},
            "required": ["city"],
        },
    },
}


def server_ready() -> bool:
    try:
        return httpx.get(f"{BASE_URL}/api/tags", timeout=1.0).status_code == 200
    except httpx.HTTPError:
        return False


def chat(
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]] | None = None,
    **options: Any,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "options": {"num_predict": 200, **options},
    }
    if tools:
        payload["tools"] = tools
    response = httpx.post(f"{BASE_URL}/api/chat", json=payload, timeout=TIMEOUT)
    response.raise_for_status()
    return response.json()


def offline_note() -> None:
    print(f"  ! Ollama 不可用（{BASE_URL}），本段用离线样本继续。")


def prompt_structure() -> None:
    """含糊的 prompt 得到含糊的结果，不是模型笨，是需求没写清。"""
    vague = [{"role": "user", "content": "说说直播挂件"}]
    precise = [
        {
            "role": "system",
            "content": (
                "你是直播运营助手。"
                "任务：用 3 条要点说明直播挂件的价值。"
                "约束：每条不超过 20 字，不编造数据，不写代码。"
                "输出格式：编号 1. 2. 3.，每行一条。"
            ),
        },
        {"role": "user", "content": "直播挂件有什么价值？"},
    ]

    print("含糊版本：")
    if server_ready():
        print("  " + chat(vague, temperature=0.7).get("message", {}).get("content", ""))
        print("\n四段式版本：")
        print("  " + chat(precise, temperature=0.3).get("message", {}).get("content", ""))
    else:
        offline_note()
        print("  直播挂件是直播间的一种互动组件，可以提升用户参与度……（发散、不可控）")
        print("\n四段式版本：")
        print("  1. 提升互动率\n  2. 延长停留时长\n  3. 带动转化")

    print("\n四段式模板（每次都套这个骨架，比「写得更有感情」有用）：")
    print("  角色   你是谁、以什么立场说话")
    print("  任务   要完成的具体动作（一个，不要五个）")
    print("  约束   字数、语气、不能做什么、数据来源")
    print("  输出格式  JSON / 编号列表 / 一句话，越具体越好")
    print("\nsystem 放长期不变的规矩，user 放这一轮的具体输入。别把每次都要变的东西写进 system。")


def few_shot() -> None:
    """给一个输入输出样例，比解释三遍规则有效。"""
    messages = [
        {"role": "system", "content": "把用户的话改写成直播间的口语播报，只输出改写结果。"},
        {"role": "user", "content": "今晚八点开播"},
        {"role": "assistant", "content": "家人们，今晚八点咱们不见不散！"},
        {"role": "user", "content": "新品立减五十"},
    ]
    print("one-shot 示例（最后一条才是真正要回答的）：")
    if server_ready():
        print("  " + chat(messages, temperature=0.5).get("message", {}).get("content", ""))
    else:
        offline_note()
        print("  家人们注意啦，新品立减五十，手慢无！")
    print("\n注意：示例是放在 assistant 角色里的，模型学的是「上一条 user 怎么被改写」。")
    print("示例别超过 3 组，多了会挤占上下文，还容易让模型照抄。")


def extract_json(text: str) -> dict[str, Any] | None:
    """从模型输出里抠出 JSON：容忍 ```json 围栏和前后废话。"""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
        cleaned = cleaned.rsplit("```", 1)[0]
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        value = json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def structured_output() -> None:
    """要 JSON 不等于会得到 JSON。必须校验，失败就带上错误重试。"""
    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": (
                "只输出 JSON，不要解释、不要 Markdown 围栏。"
                '格式：{"city": "城市名", "level": "晴|多云|雨", "advice": "一句话建议"}'
            ),
        },
        {"role": "user", "content": "北京今天晴，12 到 23 度，适合出门。"},
    ]

    result: dict[str, Any] | None = None
    raw = ""
    for attempt in range(1, 4):
        if not server_ready():
            offline_note()
            raw = '{"city": "北京", "level": "晴", "advice": "适合出门，注意早晚温差"}'
            result = extract_json(raw)
            break
        raw = chat(messages, temperature=0).get("message", {}).get("content", "")
        result = extract_json(raw)
        print(f"  第 {attempt} 次：{'解析成功' if result else '解析失败'}")
        if result is not None:
            break
        messages.append({"role": "assistant", "content": raw})
        messages.append({"role": "user", "content": "不是合法 JSON，按格式重新输出，只要 JSON。"})

    print(f"  原始输出：{raw[:120]!r}")
    print(f"  解析结果：{result}")

    if result is not None and not {"city", "level", "advice"} <= result.keys():
        print("  字段缺失：结构对了不等于字段对，还要按 schema 校验")
    print("\n三层校验，缺一不可：")
    print("  1. 能不能 parse 成 JSON")
    print("  2. 必填字段在不在")
    print("  3. 值的类型/枚举对不对（level 只能是晴/多云/雨）")
    print("任一失败都把错误原文回灌给模型重试，通常 2 次内收敛；3 次仍失败就走兜底逻辑。")


def tool_protocol_raw() -> None:
    """function calling 只是「多了一段 tools 参数」，没有任何隐藏魔法。"""
    messages = [{"role": "user", "content": "北京今天天气怎么样？"}]
    print("请求里多出的这一段，就是模型学会调工具的全部原因：")
    print(json.dumps(WEATHER_TOOL, ensure_ascii=False, indent=2))

    if server_ready():
        data = chat(messages, tools=[WEATHER_TOOL], temperature=0.1)
        print("\n真实响应（注意 content 是空串，答案在 tool_calls 里）：")
        print(json.dumps(data["message"], ensure_ascii=False, indent=2))
        print(f"\nprompt_eval_count = {data['prompt_eval_count']}（工具定义也占 token）")
    else:
        offline_note()
        print("\n真实响应（离线样本）：")
        print(
            json.dumps(
                {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "call_5mv3jlso",
                            "function": {
                                "index": 0,
                                "name": "get_weather",
                                "arguments": {"city": "北京"},
                            },
                        }
                    ],
                },
                ensure_ascii=False,
                indent=2,
            )
        )

    print("\n两个平台，两种 arguments 形态（这就是为什么要有适配层）：")
    print("  Ollama   arguments 已经是 dict")
    print("  OpenAI   arguments 是 JSON 字符串，还要再 json.loads 一次")
    print("  id 必须原样带回去，否则模型不知道哪个结果对应哪次调用")


def full_roundtrip() -> None:
    """一次工具往返 = 4 条消息。少一条，模型就会重复调工具。"""
    from agent.tools import execute_tool

    messages: list[dict[str, Any]] = [{"role": "user", "content": "北京今天天气怎么样？"}]
    if not server_ready():
        offline_note()
        print("  离线跳过真实往返，直接讲消息序列：")
        print("  1. user      北京今天天气怎么样？")
        print("  2. assistant content='' + tool_calls=[get_weather(city=北京)]")
        print("  3. tool      tool_call_id=call_5mv3jlso  content='晴，12~23℃'")
        print("  4. assistant 今天北京晴，12 到 23 度……")
        return

    first = chat(messages, tools=[WEATHER_TOOL], temperature=0.1)
    message = first["message"]
    calls = message.get("tool_calls") or []
    if not calls:
        print("  这次模型没调工具，直接回答了：")
        print(f"  {message.get('content')}")
        print("  真实模型不是确定性的，同一句话可能走不同路径——这也是为什么要写测试。")
        return

    messages.append(
        {"role": "assistant", "content": message.get("content") or "", "tool_calls": calls}
    )
    print("第 2 条消息（assistant 发起调用）：")
    print(json.dumps(calls, ensure_ascii=False, indent=2))

    for call in calls:
        function = call["function"]
        result = execute_tool(function["name"], function["arguments"])
        messages.append(
            {
                "role": "tool",
                "tool_call_id": call["id"],
                "name": function["name"],
                "content": result,
            }
        )
        print(f"\n第 3 条消息（本地执行结果，{function['name']}）：")
        print(f"  {result}")

    final = chat(messages, tools=[WEATHER_TOOL], temperature=0.1)
    print("\n第 4 条消息（模型整合后的回答）：")
    print(f"  {final['message'].get('content')}")
    print(f"\n本次共 {len(messages) + 1} 条消息，全部要存进历史。")
    print("下一轮对话如果丢掉第 2、3 条，模型会以为工具还没调过，于是再调一遍。")


def failure_modes() -> None:
    """四种一定会遇到的失败，以及每一层该怎么兜。"""
    print("1. 该调工具却不调")
    print("   原因：描述写得含糊，或问题本身可以瞎答。")
    print("   兜法：description 写清「什么时候必须用」，system 里加一句「缺数据时必须调工具」。")

    print('\n2. 参数类型不对（模型给 "城市": 123）')
    bad = {"city": 123}
    error = validate(bad)
    print(f"   校验结果：{error}")
    print("   兜法：执行前按 JSON Schema 校验，失败就把错误文本回灌让模型重填。")

    print("\n3. 幻觉参数（模型编了一个不存在的城市/字段）")
    hallucinated = {"city": "北京", "date": "明天"}
    print(f"   多余字段：{sorted(set(hallucinated) - {'city'})}")
    print("   兜法：只取 schema 里声明的字段，多余的直接丢掉，不要 ** 无脑展开。")

    print("\n4. 无限循环（拿到结果还继续调同一个工具）")
    print("   兜法：max_steps 硬上限 + 连续两次相同调用就直接中断（见第 13、14 课）。")


def validate(arguments: dict[str, Any]) -> str | None:
    """最小校验：必填 + 类型。返回 None 表示通过。"""
    if "city" not in arguments:
        return "缺少必填参数 city"
    if not isinstance(arguments["city"], str):
        return f"city 应为 string，实际是 {type(arguments['city']).__name__}"
    return None


def main() -> None:
    print(f"Ollama: {BASE_URL}  模型: {MODEL}")
    print("就绪" if server_ready() else "未就绪（离线演示）")
    for section in (
        prompt_structure,
        few_shot,
        structured_output,
        tool_protocol_raw,
        full_roundtrip,
        failure_modes,
    ):
        print(f"\n== {section.__name__} ==")
        try:
            section()
        except httpx.HTTPError as exc:
            print(f"  调用失败：{type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()


# ===== 练习 =====
# 1. 把四段式 prompt 的「约束」删掉，看输出怎么飘。
# 2. 给 tools 加第二个工具（比如 calculator），观察模型怎么在两者之间选。
# 3. 故意把 description 改成空字符串，看模型是否还会调它。
# 4. 做 exercises/ex12c.py：工具调用解析、参数校验、往返消息构造。
