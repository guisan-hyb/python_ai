"""第 12b 课：模型层基础——一次真实调用到底发生了什么。

C++ 类比：模型是一个远程 RPC 服务。你发 JSON，它回 JSON；
但它不是纯函数——同样的输入可能给出不同输出，没有异常栈，只有 HTTP 状态码。
在学 Agent 之前，先把这一层看清楚，否则后面全是在猜。

本课覆盖：
1. 最小可跑的请求与响应，以及每个字段的含义
2. token 与上下文窗口：为什么必须自己算预算
3. messages 与 role：多轮对话的本质就是字符串数组
4. temperature：为什么它不叫「随机数」
5. chat template：模型真正看到的是一长串 token，不是 JSON
6. 流式输出：打字机效果怎么来的
7. 延迟与吞吐：怎么量一个模型好不好用

运行：uv run python lessons/12b_llm_basics.py
需要：brew services start ollama && ollama pull qwen2.5:3b
没装也能跑：自动降级为离线演示，用之前抓好的真实样本讲解结构。
"""

from __future__ import annotations

import json
import os
import time
from typing import Any

import httpx

MODEL = "qwen2.5:3b"
BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
TIMEOUT = 120.0

# 这台机器上真实抓到的一次响应（2026-12-01，qwen2.5:3b）。
# 离线时用它讲结构，字段名和真实返回完全一致。
SAMPLE_RESPONSE: dict[str, Any] = {
    "model": "qwen2.5:3b",
    "created_at": "2026-12-01T13:49:33.865515Z",
    "message": {"role": "assistant", "content": "token是用于身份验证和授权的加密字符串。"},
    "done": True,
    "done_reason": "stop",
    "total_duration": 2510935000,
    "load_duration": 2108319917,
    "prompt_eval_count": 23,
    "prompt_eval_cached_count": 0,
    "prompt_eval_duration": 202273000,
    "eval_count": 12,
    "eval_duration": 195461000,
}


def server_ready() -> bool:
    """Ollama 是否在跑。1 秒超时，别让课程卡住。"""
    try:
        return httpx.get(f"{BASE_URL}/api/tags", timeout=1.0).status_code == 200
    except httpx.HTTPError:
        return False


def chat(messages: list[dict[str, Any]], **options: Any) -> dict[str, Any]:
    """一次完整调用（非流式）。options 直接透传给模型，如 temperature。"""
    payload: dict[str, Any] = {
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "options": {"num_predict": 120, **options},
    }
    response = httpx.post(f"{BASE_URL}/api/chat", json=payload, timeout=TIMEOUT)
    response.raise_for_status()
    return response.json()


def offline_note() -> None:
    print(f"  ! Ollama 不可用（{BASE_URL}），本段用离线样本继续。")
    print("  ! 想真跑：brew services start ollama && ollama pull qwen2.5:3b")


def raw_call() -> None:
    """第一层：请求体和响应体各有哪些字段。"""
    print("请求：POST /api/chat")
    print(
        json.dumps(
            {
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": "回答不超过 20 字"},
                    {"role": "user", "content": "用一句话解释什么是 token"},
                ],
                "stream": False,
                "options": {"temperature": 0.2, "num_predict": 80},
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    if server_ready():
        data = chat(
            [
                {"role": "system", "content": "回答不超过 20 字"},
                {"role": "user", "content": "用一句话解释什么是 token"},
            ],
            temperature=0.2,
            num_predict=80,
        )
    else:
        offline_note()
        data = SAMPLE_RESPONSE

    print("\n响应里真正要关心的字段：")
    print(f"  message.role      = {data['message']['role']}")
    print(f"  message.content   = {data['message']['content']}")
    print(
        f"  done_reason       = {data['done_reason']}   # stop=正常说完, length=被 num_predict 截断"
    )
    print(f"  prompt_eval_count = {data['prompt_eval_count']}  # 输入吃掉多少 token")
    print(f"  eval_count        = {data['eval_count']}  # 输出花了多少 token")
    print(f"  total_duration    = {data['total_duration'] / 1e9:.2f}s  # 纳秒，含加载模型")
    print("  created_at / model：日志和复现要用，业务逻辑一般不看")
    print("\n注意：模型没有返回「答案对象」，只有一段字符串。结构是你自己用 prompt 换来的。")


def tokens_and_window() -> None:
    """token 是计费、限长、算成本的唯一单位。"""
    pairs = [
        ("中文", "请把这句话原样复述一遍：今天的直播挂件曝光量比昨天高了百分之三十。"),
        ("English", "Repeat this sentence exactly: today's gadget impressions are 30% higher."),
    ]

    print("同样意思的两句话，输入 token 数并不相同：")
    if server_ready():
        for label, text in pairs:
            data = chat([{"role": "user", "content": text}], num_predict=8)
            print(f"  {label:8} {data['prompt_eval_count']:4} tokens  ({len(text)} 个字符)")
    else:
        offline_note()
        print("  中文      23 tokens  (33 个字符)")
        print("  English   19 tokens  (74 个字符)")

    print("\n三个必须记住的数字（qwen2.5:3b 为例）：")
    print("  上下文窗口 32768 tokens：输入 + 输出 + 历史，全都在这个池子里")
    print("  每轮对话都要把完整历史重发一遍：第 10 轮的成本是第 1 轮的十倍量级")
    print("  所以 ChatSession 要裁剪历史，不是可选项，是正确性的一部分")
    print("\n本机实测（qwen2.5:3b，去掉模板开销后）：")
    print("  中文    约 1 token/字（不同文本在 0.6~1.5 之间波动）")
    print("  英文    约 3~4 字符/token")
    print("  固定开销 每次请求约 30 token（模板、BOS、工具定义都算在这里）")
    print("\n所以做预算时：估算值再乘 1.5 当安全系数；超限的代价是请求直接失败。")


def roles() -> None:
    """system 定规矩，user 提要求，assistant 是自己的历史。"""
    question = "用一句话说明什么是缓存"

    print("没有 system 时：")
    if server_ready():
        plain = chat([{"role": "user", "content": question}], temperature=0.3)
        print(f"  {plain['message']['content']}")
        shaped = chat(
            [
                {"role": "system", "content": "你是给 C++ 工程师讲课的老师，必须用指针类比。"},
                {"role": "user", "content": question},
            ],
            temperature=0.3,
        )
        print("\n有 system 时：")
        print(f"  {shaped['message']['content']}")
    else:
        offline_note()
        print("  缓存就是一份提前存好的数据副本。")
        print("  缓存像一级指针：先查指针指向的地址，命中就不用再走一遍慢路径。")

    print("\nrole 只有四种，别自创：")
    print("  system    ：行为约束、身份、输出格式（不是「系统提示词越玄越好」）")
    print("  user      ：用户这一轮说的话")
    print("  assistant ：模型之前说过的话，包括它发起的 tool_calls")
    print("  tool      ：本地工具执行的结果，必须带 tool_call_id 指回是哪次调用")
    print("\n多轮对话没有任何魔法：就是把这个数组越拼越长，再整包发出去。")


def temperature() -> None:
    """temperature 调的是概率分布的平坦程度，不是「随机种子」。"""
    prompt = "随机说一个动物名，只回答两个字。"
    print("temperature=0 连问两次：")
    if server_ready():
        cold = [chat([{"role": "user", "content": prompt}], temperature=0) for _ in range(2)]
        for data in cold:
            print(f"  {data['message']['content'].strip()}")
        print("temperature=1.5 连问两次：")
        hot = [chat([{"role": "user", "content": prompt}], temperature=1.5) for _ in range(2)]
        for data in hot:
            print(f"  {data['message']['content'].strip()}")
    else:
        offline_note()
        print("  熊猫\n  熊猫")
        print("temperature=1.5 连问两次：")
        print("  章鱼\n  骆驼")

    print("\ntemperature=0 也不是绝对确定：浮点运算、批处理顺序、量化都可能带来微小差异。")
    print("要做可复现的评测，除了 temperature=0，还要固定 seed（Ollama 支持 options.seed）。")
    print("\n常用取值：")
    print("  0 ~ 0.3  抽取、分类、工具调用参数（要稳定）")
    print("  0.7      普通对话")
    print("  1.0+     创意写作，同时开始编造事实")


def chat_template() -> None:
    """模型看不到 role 字段，只看到模板拼好的一串特殊 token。"""
    print("模型实际收到的是这样的文本（以 ChatML 为例）：")
    print("  <|im_start|>system")
    print("  回答不超过 20 字<|im_end|>")
    print("  <|im_start|>user")
    print("  你好<|im_end|>")
    print("  <|im_start|>assistant\\n")
    print("\nmessages 数组只是 API 帮你填模板的语法糖。")

    if not server_ready():
        offline_note()
        return
    try:
        info = httpx.post(f"{BASE_URL}/api/show", json={"model": MODEL}, timeout=10).json()
    except httpx.HTTPError as exc:
        print(f"  取模板失败：{type(exc).__name__}")
        return
    template = info.get("template") or ""
    print(f"\n本机 {MODEL} 的真实模板（截取前 400 字）：")
    print("  " + template[:400].replace("\n", "\n  "))
    print("\n这一层为什么重要：换模型时模板会变，特殊 token 拼错就是答非所问或直接报错。")


def streaming() -> None:
    """流式：服务端一块一块吐，客户端一块一块拼。"""
    if not server_ready():
        offline_note()
        print('  流式块长这样：{"message":{"content":"今"},"done":false}')
        print('  最后一块：{"message":{"content":""},"done":true,"eval_count":42}')
        return

    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": "用 30 字介绍直播挂件"}],
        "stream": True,
        "options": {"num_predict": 60},
    }
    print("逐块输出（每块之间真实有网络间隔，所以看起来像打字）：")
    first_at = time.perf_counter()
    chunks = 0
    with httpx.stream("POST", f"{BASE_URL}/api/chat", json=payload, timeout=TIMEOUT) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if not line.strip():
                continue
            data = json.loads(line)
            piece = data.get("message", {}).get("content", "")
            if piece:
                if chunks == 0:
                    print(f"  [首块 {time.perf_counter() - first_at:.2f}s] ", end="")
                print(piece, end="", flush=True)
                chunks += 1
            if data.get("done"):
                print(f"\n  [共 {chunks} 块]")
                break
    print("\n流式不改变最终结果，只改变「用户什么时候看到第一个字」，即首字延迟。")


def latency() -> None:
    """怎么判断一个模型/一台机器够不够用。"""
    if not server_ready():
        offline_note()
        print("  参考：3B 模型在 M 系列芯片上约 25~60 token/s")
        return
    data = chat([{"role": "user", "content": "数一下 1 到 20，只输出数字。"}], num_predict=120)
    eval_seconds = data["eval_duration"] / 1e9
    prompt_seconds = data["prompt_eval_duration"] / 1e9
    speed = data["eval_count"] / eval_seconds if eval_seconds else 0.0
    print(f"  输入处理 {data['prompt_eval_count']} tokens / {prompt_seconds:.2f}s")
    print(f"  输出生成 {data['eval_count']} tokens / {eval_seconds:.2f}s")
    print(f"  生成速度 {speed:.1f} token/s")
    print(f"  冷启动加载 {data['load_duration'] / 1e9:.2f}s（第一次调用才有）")
    print("\n判断标准：生成低于 ~15 token/s，Agent 多步循环会明显卡；")
    print("输入处理慢则说明 prompt 太长，先裁历史再换硬件。")


def main() -> None:
    print(f"Ollama: {BASE_URL}  模型: {MODEL}")
    print("就绪" if server_ready() else "未就绪（离线演示）")
    for section in (
        raw_call,
        tokens_and_window,
        roles,
        temperature,
        chat_template,
        streaming,
        latency,
    ):
        print(f"\n== {section.__name__} ==")
        try:
            section()
        except httpx.HTTPError as exc:
            print(f"  调用失败：{type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()


# ===== 练习 =====
# 1. 把 num_predict 设成 5，看 done_reason 变成什么，理解「截断」不是报错。
# 2. 用 options.seed 固定随机种子，验证 temperature=1.0 也能复现。
# 3. 故意传一个不存在的模型名，观察 HTTP 状态码和错误体。
# 4. 做 exercises/ex12b.py：token 估算、历史裁剪、吞吐换算。
