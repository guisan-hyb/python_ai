# Redis Lua 脚本入门：语法、原子性与实战

> 环境：Redis 7.4-alpine（容器 `redis-practice`）、redis-py 8.2.1、Python 3.13，核对日期 2026-12-16。
> 配套阅读：[Redis 事务入门](./redis-transactions.md)、[数据库对比](./database-comparison.md)、[练习代码](../02_advanced/08_redis操作/01_redis操作.py)。

## 1. 为什么 Redis 里会有 Lua

Redis 支持在服务端执行 Lua 脚本，核心价值有两个：

- **原子性**：脚本执行期间不会插入其他客户端的命令，适合“读—判断—写”这类组合操作。
- **减少往返**：多条命令合并成一次网络请求，逻辑在服务端完成。

和 `WATCH` 乐观锁相比：

| 方案 | 冲突处理 | 适用场景 |
| --- | --- | --- |
| `WATCH` + `MULTI/EXEC` | 冲突时整单放弃，客户端重试 | 冲突概率低、逻辑不固定 |
| Lua 脚本 | 服务端一次执行，无重试 | 冲突概率高、逻辑固定 |

注意：Lua 在 Redis 里是**沙箱运行**，不是通用运行环境。没有 `os`、`io`、文件系统，也不能创建全局变量。

## 2. Lua 语法速查

### 2.1 变量与类型

```lua
local name = "Alice"        -- 字符串
local age = 18               -- 数字（Lua 5.1 只有 double）
local ok = true              -- 布尔
local nothing = nil          -- 空值
local list = {1, 2, 3}       -- 数组，下标从 1 开始
local user = {name = "Bob", age = 20}  -- 字典
```

- 变量默认是全局的，**在 Redis 里必须写 `local`**，否则会报 `Attempt to create global variable`。
- 字符串拼接用 `..`，长度用 `#`。

```lua
local msg = "hello" .. " " .. "redis"
local n = #list              -- 3
```

### 2.2 条件与循环

```lua
if age >= 18 then
    -- ...
elseif age >= 12 then
    -- ...
else
    -- ...
end

for i = 1, 3 do              -- 1, 2, 3
    -- ...
end

for index, value in ipairs(list) do
    -- index 从 1 开始
end

for key, value in pairs(user) do
    -- 遍历字典
end

while condition do
    -- ...
end
```

Lua 5.1 **没有 `continue`**，需要把逻辑反过来写，或用嵌套 `if`。

### 2.3 表（table）

table 同时充当数组和字典：

```lua
local t = {}
t[1] = "a"
t.name = "Bob"
table.insert(t, "b")         -- 追加到数组末尾
table.remove(t, 1)           -- 删除下标 1
local joined = table.concat({"a", "b"}, ",")  -- "a,b"
```

- 数组下标从 **1** 开始，不是 0。
- 表中出现 `nil` 会形成“洞”，`#t` 的结果不可靠，Lua 转 Redis 数组时也会在第一个 `nil` 处截断。

### 2.4 函数与常用库

```lua
local function add(a, b)
    return a + b
end

local s = string.format("%s-%d", "id", 7)
local n = tonumber("42")     -- 字符串转数字
local str = tostring(42)     -- 数字转字符串
local floor = math.floor(3.9)
```

Redis 沙箱提供的基础库主要是 `string`、`table`、`math`、`cjson`、`cmsgpack`、`bit`、`struct`，以及 `redis.*` 接口。

## 3. Redis 里的脚本运行机制

基本命令：

```bash
EVAL "return redis.call('GET', KEYS[1])" 1 demo:key
```

- `1` 是 key 的数量，后面依次是 key 和参数。
- 脚本里通过 `KEYS[1..n]` 访问 key，通过 `ARGV[1..n]` 访问参数。
- key 必须显式传入，不要在脚本里 `KEYS *` 或 `SCAN`。

`redis.call` 与 `redis.pcall`：

```lua
local value = redis.call("GET", KEYS[1])   -- 出错会中断脚本并抛给客户端
local result = redis.pcall("GET", KEYS[1]) -- 出错返回 {err = "..."}，脚本继续
```

原子性边界：

- 脚本执行期间不会插入其他客户端命令，**但脚本不是事务，没有回滚**。脚本中途报错时，报错前已经执行的写命令仍然生效。
- 脚本会阻塞 Redis 主线程，必须短小，避免大循环和重计算。
- Redis 7.4 内置的是 **Lua 5.1**（可用 `EVAL "return _VERSION" 0` 验证）。

返回值转换（RESP2）：

| Lua 返回值 | Redis 返回 |
| --- | --- |
| number | 整数（小数会被截断） |
| string | bulk string |
| table | 数组，遇到第一个 `nil` 停止 |
| `true` | 1 |
| `false` / `nil` | nil |
| `redis.pcall` 的错误表 | 错误响应 |

## 4. 从 redis-cli 到 Python

在容器里直接验证：

```bash
docker exec redis-practice redis-cli -a redis123456 --no-auth-warning \
  EVAL "return redis.call('GET', KEYS[1])" 1 demo:key
```

Python 直接执行：

```python
SCRIPT = "return redis.call('GET', KEYS[1])"
value = r.eval(SCRIPT, 1, "demo:key")
```

生产里更推荐缓存脚本，避免每次传输脚本文本：

```python
script = r.register_script(SCRIPT)   # 返回 Script 对象，内部缓存 SHA

value = script(keys=["demo:key"])
value = script(keys=["demo:key"], args=["extra"])
```

`Script` 对象第一次调用会走 `EVALSHA`，遇到 `NOSCRIPT`（脚本缓存被清空）会自动回退到 `EVAL`。实测：

```text
Script sha: d3c21d0c2b9ca22f82737626a27bcaf5d288f99f
script result: hello
```

手动管理脚本缓存：

```bash
SCRIPT LOAD "return 1"
SCRIPT EXISTS <sha>
SCRIPT FLUSH          # 清空所有脚本缓存，慎用
```

## 5. 实战脚本合集

### 5.1 库存扣减

```lua
local stock = tonumber(redis.call('GET', KEYS[1]) or '0')
if stock <= 0 then
    return -1
end
redis.call('DECR', KEYS[1])
return stock - 1
```

```python
STOCK_SCRIPT = """
local stock = tonumber(redis.call('GET', KEYS[1]) or '0')
if stock <= 0 then
    return -1
end
redis.call('DECR', KEYS[1])
return stock - 1
"""

remaining = r.eval(STOCK_SCRIPT, 1, "stock:1001")  # -1 表示库存不足
```

实测：库存 5 返回 4；库存 0 返回 -1。

### 5.2 固定窗口限流

```lua
local current = redis.call('INCR', KEYS[1])
if current == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
if current > tonumber(ARGV[2]) then
    return 0
end
return 1
```

```python
allowed = r.eval(RATE_SCRIPT, 1, "rate:user:1", 10, 2)
```

含义：10 秒窗口内最多 2 次。实测连续三次返回 `[1, 1, 0]`，key 的 TTL 为 10 秒。

说明：被拒绝的请求也会让计数器继续增加，这是固定窗口的常见行为；如果需要更平滑，可改用 ZSet 滑动窗口或令牌桶。

### 5.3 安全释放分布式锁

```lua
if redis.call('GET', KEYS[1]) == ARGV[1] then
    return redis.call('DEL', KEYS[1])
end
return 0
```

```python
released = r.eval(LOCK_SCRIPT, 1, "lock:order:1", token)
```

只有 value 等于自己持有的 token 才删除，避免误删别人的锁。实测：token 不匹配返回 0，匹配返回 1。

### 5.4 批量扣减，先检查再执行

```lua
for i = 1, #KEYS do
    local stock = tonumber(redis.call('GET', KEYS[i]) or '0')
    if stock < tonumber(ARGV[i]) then
        return {0, i}
    end
end
for i = 1, #KEYS do
    redis.call('DECRBY', KEYS[i], ARGV[i])
end
return {1, 0}
```

```python
ok, failed_index = r.eval(
    BATCH_SCRIPT, 2,
    "stock:1", "stock:2",
    2, 1,
)
```

返回 `{0, i}` 表示第 i 个商品库存不足，此时**还没有执行任何扣减**；返回 `{1, 0}` 表示全部扣减成功。实测：

```text
batch bad: [0, 2]
after bad: ['5', '1']
batch ok: [1, 0]
after ok: ['3', '0']
```

这是用“先全量检查、再全量执行”模拟出的 all-or-nothing 逻辑，而不是真正的回滚。

## 6. 常见坑

- **`KEYS` 和 `ARGV` 混用**：key 必须通过 `numkeys` 后面传入，参数放在末尾；写错会导致集群路由或参数读取错误。
- **数字与字符串**：`GET` 返回字符串，参与算术前先 `tonumber`；`DECRBY` 的参数可以是数字字符串。
- **没有 `continue`**：Lua 5.1 只能改逻辑结构。
- **全局变量**：Redis 沙箱禁止创建全局变量，一律 `local`。
- **数组从 1 开始**：`#KEYS` 是最后一个下标，不存在 `KEYS[0]`。
- **nil 截断数组**：返回 table 时第一个 `nil` 之后的内容不会返回。
- **脚本不是事务**：中途出错不回滚，写操作可能部分生效。
- **阻塞风险**：脚本越长，主线程阻塞越久；不要在里面做全量扫描。
- **Cluster 限制**：脚本访问的所有 key 必须在同一个 slot，可用 `{order:1}` 这类 hash tag 固定。
- **缓存失效**：改了脚本内容，SHA 会变；`register_script` 会得到新对象，旧客户端缓存需重建。
- **持久化**：脚本原子执行不等于数据落盘，AOF `everysec` 仍可能丢约 1 秒数据。

## 7. 什么时候用 Lua，什么时候别用

适合：

- 库存扣减、余额变更这类“读—判断—写”组合。
- 固定窗口限流、滑动窗口、令牌桶。
- 安全释放锁、原子比较并设置。
- 批量预检查后统一执行。

不适合：

- 大循环、复杂计算、序列化大对象。
- 需要跨多个 slot 的操作（Cluster 下会失败）。
- 频繁变更的业务逻辑（脚本难测试、难复用）。
- 需要真正回滚的场景（请回到关系型数据库事务）。

Redis 7.0+ 还提供 **Functions**（`FUNCTION LOAD`），把脚本作为服务端函数管理，适合更正式的复用；入门阶段先把 `EVAL` / `EVALSHA` / `register_script` 用熟即可。

## 8. 小结

- Lua 脚本在 Redis 里解决的是“原子执行 + 减少往返”，不是通用编程。
- 语法重点：`local`、table 从 1 开始、没有 `continue`、字符串拼接 `..`。
- 脚本通过 `KEYS` / `ARGV` 取参，用 `redis.call` 操作数据。
- 原子不等于可回滚，也不等于持久化。
- Python 里优先用 `register_script`，让客户端自动走 `EVALSHA`。
