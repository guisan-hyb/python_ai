"""第 12d 课：依赖包导读——每个包解决什么问题，最小用法长什么样。

C++ 类比：这是给你一张「第三方库地图」。
你不会指望记住整个 Boost 的 API，但你要知道哪个头文件解决哪类问题，
剩下的查文档。Python 生态同理，先建立映射，再谈熟练。

本课覆盖（全部离线可跑，不需要联网）：
1. pydantic   把「收到的字典」变成「校验过的对象」
2. fastapi    把函数变成 HTTP 接口
3. httpx      发请求，以及怎么在测试里假装有网络
4. pandas     表格数据，向量化替代手写循环
5. matplotlib 画图并落盘
6. streamlit  几十行做出可交互页面（独立进程）

运行：uv run python lessons/12d_package_tour.py
"""

from __future__ import annotations

from importlib.metadata import version
from pathlib import Path

# 输出目录：项目里的 .cache，避免污染仓库根目录
OUT = Path(".cache/lesson12d")


def pydantic_tour() -> None:
    """输入永远不可信，先校验再用。"""
    from pydantic import BaseModel, Field, ValidationError

    class ChatRequest(BaseModel):
        message: str = Field(min_length=1, max_length=2000)
        temperature: float = Field(default=0.2, ge=0, le=2)

    request = ChatRequest(message="你好", temperature=1)
    print(f"  合法输入：{request}")
    print(f"  类型已被转换：temperature 是 {type(request.temperature).__name__}")

    for payload in ({"message": ""}, {"message": "hi", "temperature": 9}):
        try:
            ChatRequest(**payload)
        except ValidationError as exc:
            first = exc.errors()[0]
            print(f"  非法输入 {payload} -> {first['loc'][0]}: {first['msg']}")

    print("\n它替代的是你手写的一大串 if not isinstance(...) 和边界检查。")
    print("FastAPI 的请求体校验、配置读取、结构化输出校验，底层都是它。")


def fastapi_tour() -> None:
    """FastAPI 的价值：类型注解直接变成文档、校验和序列化。"""
    from fastapi.testclient import TestClient

    from api.main import app

    client = TestClient(app)
    health = client.get("/health")
    print(f"  GET /health -> {health.status_code} {health.json()}")

    chat = client.post("/chat", json={"message": "北京天气怎么样？"})
    print(f"  POST /chat  -> {chat.status_code} {chat.json()}")

    bad = client.post("/chat", json={"message": ""})
    print(f"  空 message  -> {bad.status_code}（422 是 pydantic 校验拦下来的）")
    print("\nTestClient 不需要真的起服务器，测试里直接调用，这是它比 Flask 省事的地方。")
    print("真跑：uv run uvicorn api.main:app --reload，然后开 http://127.0.0.1:8000/docs")


def httpx_tour() -> None:
    """发请求只是它的一半用途；另一半是「可注入的传输层」，方便测试。"""
    import httpx

    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(f"{request.method} {request.url}")
        return httpx.Response(200, json={"echo": request.url.path})

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport, base_url="https://example.test") as client:
        print(f"  GET /ping      -> {client.get('/ping').json()}")
        print(f"  POST /chat     -> {client.post('/chat', json={}).json()}")
    print(f"  实际发出的请求：{seen}")

    print("\n三个必须设的参数，否则线上必出事：")
    print("  timeout=10      不设就是无限等待")
    print("  limits=...      连接池上限，防止句柄耗尽")
    print("  follow_redirects=False  默认不跟随，跨域跳转要显式开")
    print("\n真调用 Ollama 时也是它：httpx.post('http://127.0.0.1:11434/api/chat', json=...)")


def pandas_tour() -> None:
    """表格数据：先想清楚「按什么分组、算什么」，而不是写 for 循环。"""
    import pandas as pd

    frame = pd.DataFrame(
        {
            "gadget": ["挂件A", "挂件A", "挂件B", "挂件B", "挂件C"],
            "date": ["11-29", "11-30", "11-29", "11-30", "11-30"],
            "impressions": [12000, 15000, 800, 950, 3000],
        }
    )
    print(f"  原始行数：{len(frame)}")

    total = frame.groupby("gadget", as_index=False)["impressions"].sum()
    print(f"  按挂件汇总：\n{total.to_string(index=False)}")

    top = total.sort_values("impressions", ascending=False).head(2)
    print(f"\n  Top2：{top['gadget'].tolist()}")
    print(f"  合计曝光：{int(frame['impressions'].sum())}")
    print(f"  列类型：{frame.dtypes.to_dict()}")

    print("\n三个概念就够入门：DataFrame 是表，groupby 是分组，agg/sum 是聚合。")
    print("和 C++ 的区别：不要自己写双层循环，先描述「要什么结果」，库来做执行计划。")


def matplotlib_tour() -> None:
    """画图：先选后端，再谈样式。服务器上没有显示器，必须用 Agg。"""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / "impressions.png"

    days = ["11-27", "11-28", "11-29", "11-30"]
    values = [9800, 11200, 12000, 15000]

    figure, axes = plt.subplots(figsize=(6, 3))
    axes.plot(days, values, marker="o")
    axes.set_title("Daily impressions")
    axes.set_ylabel("impressions")
    figure.tight_layout()
    figure.savefig(target, dpi=120)
    plt.close(figure)

    print(f"  已保存 {target}（{target.stat().st_size} 字节）")
    print("  纯数字 + 英文标签先跑通；中文字体是第 16 课单独要解决的坑。")
    print("  plt.close(figure) 必须写，否则批量画图会泄漏内存。")


def streamlit_tour() -> None:
    """Streamlit 不是库，是一个「脚本重新执行」的运行时。"""
    print(f"  已安装版本：{version('streamlit')}")
    print("\n  最小应用只需要这些行（写在 app.py 里，不是这里）：")
    print("    import streamlit as st")
    print('    st.title("直播看板")')
    print('    n = st.slider("天数", 1, 30, 7)')
    print('    st.write(f"最近 {n} 天数据")')
    print("\n  启动：uv run streamlit run app.py")
    print("  心智模型：每次交互都从头重跑整个脚本，所以别在里面写全局可变状态。")
    print("  缓存用 @st.cache_data，否则每次点按钮都重新读文件。")


def summary_table() -> None:
    rows = [
        ("pydantic", "数据校验/类型转换", "第 14、18 课，api/main.py"),
        ("fastapi", "HTTP 接口 + 自动文档", "第 14、18 课，api/"),
        ("httpx", "HTTP 客户端（含测试替身）", "第 12b/12c/17 课"),
        ("pandas", "表格计算", "第 15、16 课，综合项目"),
        ("matplotlib", "静态图", "第 16 课，综合项目"),
        ("streamlit", "快速交互页面", "第 18 课，综合项目"),
    ]
    print(f"  {'包':<12}{'解决什么':<24}{'用在哪'}")
    for name, purpose, where in rows:
        print(f"  {name:<12}{purpose:<24}{where}")
    print("\n  pytest / ruff 是开发期工具，不进运行时依赖，所以不在上表。")


def main() -> None:
    for section in (
        pydantic_tour,
        fastapi_tour,
        httpx_tour,
        pandas_tour,
        matplotlib_tour,
        streamlit_tour,
        summary_table,
    ):
        print(f"\n== {section.__name__} ==")
        section()


if __name__ == "__main__":
    main()


# ===== 练习 =====
# 1. 给 ChatRequest 加一个 language 字段，只允许 "zh" / "en"，用 Literal 实现。
# 2. 用 httpx.MockTransport 模拟 500 错误，写出「重试两次后放弃」的测试。
# 3. 把 pandas 那段换成自己造的 20 行数据，算出每个挂件的平均曝光。
# 4. 做 exercises/ex12d.py：给这六个包各写一个最小用例。
