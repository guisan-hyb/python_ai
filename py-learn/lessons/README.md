# 课程表：C++ 开发者视角的 Python

21 课，每课都是一个能直接运行的脚本，注释里标了对应的 C++ 概念。

第 12 课之后是一条从「会写 Python」到「能写 Agent」的坡道：
先补模型层（12b）、工具协议（12c）、依赖地图（12d），再进 Agent 实战（13、14）。

| # | 主题 | 对应的 C++ 知识 | 这一课要打破的直觉 |
| --- | --- | --- | --- |
| 01 | 变量、类型与对象 | 变量 / 指针 / 拷贝构造 | 赋值不是拷贝，类型属于对象 |
| 02 | 字符串 | `std::string` | str 不可变，文本与字节要显式转换 |
| 03 | 容器与拷贝 | vector / map / set / pair | 浅拷贝会让嵌套结构共享 |
| 04 | 控制流与推导式 | for / switch / 算法库 | for 是遍历而不是计数 |
| 05 | 函数与参数 | 值传递 / 引用传递 / 模板 | 只有对象引用传递，默认参数只算一次 |
| 06 | 类与数据类 | class / struct / 继承 | 无真 private，鸭子类型，dataclass 省样板 |
| 07 | 异常与资源管理 | RAII / 析构函数 | 用 with 代替析构，异常即正常流程 |
| 08 | 迭代器与生成器 | 迭代器 / 惰性求值 | yield 让「循环」变成可暂停的函数 |
| 09 | 模块与包 | #include / 命名空间 / 链接 | 导入是运行时行为，循环导入是真问题 |
| 10 | 并发与异步 | std::thread / future | GIL 决定 IO 与 CPU 场景选型不同 |
| 11 | 标准库工具箱 | STL + 系统 API | 路径、JSON、正则、日志全都自带 |
| 12 | 工程化 | CMake / 单测 / 静态检查 | 测试与检查是日常，不是额外工作 |
| 12b | 模型层基础 | 远程 RPC + 无异常栈 | 模型返回的是一段文本，不是结构化对象 |
| 12c | 提示词与工具协议 | 松散 RPC 协议 | 模型不遵守格式是常态，校验是必需项 |
| 12d | 依赖包导读 | 第三方库地图 | 先知道包解决什么问题，再查 API |
| 13 | Agent 实战一：工具调用与记忆 | 回调 / 插件注册 | 模型只决定调什么，执行永远在本地 |
| 14 | Agent 实战二：错误恢复 | 异常安全 / 重试 | 超时、工具报错、死循环都要兜底 |
| 15 | 数据处理（pandas） | vector + 手写聚合 | 向量化表达，索引与类型由库管 |
| 16 | 数据可视化（matplotlib） | 无标准库对应 | Agg 后端、中文字体是必踩的坑 |
| 17 | 网络请求与抓取（httpx） | libcurl | 超时、连接池、重试是默认要求 |
| 18 | 部署与交付 | CMake / 打包 / 运维 | 本地能跑不等于能上线 |

## 每课怎么用

```bash
uv run python lessons/01_variables_types.py   # 先跑，看输出
```

1. 读文件头的对照说明，先猜输出
2. 运行，对答案
3. 改一个值或一行代码，再跑，验证你的模型
4. 做 `exercises/exNN.py`：补完 TODO 后运行，断言全过会打印「练习 NN 通过」
5. 卡住再看 `solutions/solNN.py`（01–04 无参考答案，已由你独立完成）

练习与课程一一对应，目前 01–12、12b–12d、13、14 都有练习和参考答案；
15–18 暂时只有讲义，练习待补。

## 卡在第 12 课之后时，按这个顺序走

1. `12b` 跑两遍：第一遍只看输出，第二遍改 `num_predict`、`temperature` 再跑
2. `ex12b`：token 估算和历史裁剪，写完能解释「为什么会话要裁」
3. `12c`：重点看 `tool_protocol_raw` 和 `full_roundtrip` 两段，那是 13 课的全部地基
4. `ex12c`：把解析、校验、回填消息自己写一遍
5. `12d` + `ex12d`：六个包各写一个最小用例，不求记住 API
6. `13` + `ex13`：先读 `trace_messages` 的消息序列，再写 `run` 和孤儿消息检测
7. `14` + `ex14`：重试、超时、错误归类，三层兜底各写一个

标准很简单：合上文件能写出 `exNN.py` 里那些函数，就算过。
写不出来就回到对应课程的那一段，不要往前赶。

## 本地模型怎么起

12b 之后默认用本机 Ollama，不联网也能跑：

```bash
brew services start ollama
ollama pull qwen2.5:3b          # 约 1.9GB，跑一次就够
uv run python lessons/12b_llm_basics.py
```

Ollama 没起来时，12b/12c/13 会自动降级：
12b/12c 用内置的真实响应样本讲解，13 回退 `MockLLM`，课程不会中断。

想强制用假模型（比如在飞机上）：

```bash
PY_LEARN_LLM=mock uv run python lessons/13_agent_tool_calling.py
```

## 课程之后：综合项目

`projects/live_dashboard/` 把 15–18 课串起来：CSV → pandas → matplotlib →
Streamlit 看板 → Agent 问答 → FastAPI 接口 → Dockerfile。

```bash
uv run streamlit run projects/live_dashboard/app.py
uv run uvicorn projects.live_dashboard.api:app --reload
```

## 进度自检

```bash
for f in lessons/*.py; do uv run python "$f" > /dev/null && echo "OK $f"; done
```

21 课全部 OK，说明你对每个语法点都至少跑通过一次。
其中 12b/12c/13 在 Ollama 未启动时会走离线分支，仍然算通过。
