# MongoDB 聚合管道（Aggregation Pipeline）入门

> 环境：MongoDB 7.0.50（容器 `mongo-practice`）、pymongo 4.20.3、Python 3.13，核对日期 2026-12-17。
> 配套练习见 [`01_mongo基本操作.py`](../02_advanced/09_MongoDB操作/01_mongo基本操作.py) 的 `use_pipeline()`，数据库选型对比见 [database-comparison.md](./database-comparison.md)。

## 1. 一句话理解


聚合管道就是一条**工厂流水线**：一堆文档从入口进去，依次流过一个个「阶段」（stage），每个阶段只做一件事（筛选 / 分组 / 排序 / …），改造完的文档传给下一个阶段，最后出来的就是你要的结果。

你这段代码就是 3 道工序：

```text
users 集合（5 条文档）
    │
    ▼
$match  age > 18          ← 把不合格的文档从流水线上剔除
    │
    ▼
$group  按 gender 分组     ← 每组合并成 1 条新文档，顺便算 count、avg
    │
    ▼
$sort   按 user_count 降序 ← 只调整顺序
    │
    ▼
返回游标（M 组 1 条、F 组 1 条）
```

- `find()` 只能把文档**原样取出来**（顶多做投影）；
- `aggregate()` 能**边取边算**：分组、求平均、跨集合关联、展开数组……凡是「取出来还要算一下」的需求都靠它。
- 类比 SQL：`find` ≈ `SELECT ... WHERE`，`aggregate` ≈ `SELECT + WHERE + GROUP BY + ORDER BY + JOIN` 的全套组合。

## 2. 先跑你这段代码：三处问题实测


以下所有实测基于 `practice.users` 当时的数据快照（已给每条补上 `gender` 字段）：

```text
{'name': 'alice',  'age': 25, 'gender': 'F', 'city': 'Beijing'}
{'name': 'zhaoliu', 'age': 25, 'gender': 'M'}
{'name': 'wangwu', 'age': 24, 'gender': 'F'}
{'name': 'dave',   'age': 20, 'gender': 'M', 'city': 'Shenzhen'}
{'name': 'guisan', 'age': 19, 'gender': 'M', 'city': 'beijing'}
```

MongoDB 集合**不要求字段统一**——有的文档没有 `gender`、没有 `city`，照样存。这是它和 MySQL 最大的思维差异，也是下面坑的根源。

### 2.1 坑一：`"gt": 18` 少了 `$` —— 不报错，静默返回 0 条


你写的是 `{"$match": {"age": {"gt": 18}}}`。正确写法操作符要带 `$`：`{"$gt": 18}`。

实测（aggregate 与 find 行为一致）：

```text
aggregate({"age": {"gt": 18}})  → 0 条      # 不报错！
find({"age": {"gt": 18}})       → 0 条      # 同样不报错
find({"age": {"$gt": 18}})      → 5 条      # 正常
```

为什么**不报错**：MongoDB 规定「不带 `$` 的嵌套文档」在查询里表示**全等比较的普通值**。所以它把你的条件读成：

```text
age == {"gt": 18}    # 找 age 字段值恰好等于这个子文档的记录
```

没有任何文档的 age 是一个字典，于是永远匹配 0 条。这是最阴险的一类错误——**代码正常跑、结果为空、不抛异常**。记住：**比较操作符（$gt/$gte/$lt/$lte/$ne/$in…）必须以 `$` 开头**。

### 2.2 坑二：`practice.users` 没有 `gender` 字段 —— 全部归到 `_id: None` 一组


把 `$gt` 修好后，用你原来的管道（去掉 `$sort` 干扰）执行：

```python
pipeline = [
    {"$match": {"age": {"$gt": 18}}},
    {"$group": {"_id": "$gender", "use_count": {"$sum": 1}, "avg_age": {"$avg": "$age"}}},
]
# 实测输出：
# [{'_id': None, 'use_count': 5, 'avg_age': 22.6}]
```

结果只有一组，`_id` 是 `None`，5 个人被归到了同一组。

原因：`"$gender"` 是**字段引用**，意为「取每条文档 gender 字段的值当分组键」。当时数据里根本没有 `gender` 字段，取不到值就统一算作 `None`，于是全部文档都进了 `None` 组。

这不是报错，是「缺失字段 = 一个合法的分组值」的设定。处理办法两选一：

- **补数据**：`coll.update_one({"name": "guisan"}, {"$set": {"gender": "M"}})`（本文演示采用）；
- **过滤掉缺失的**：在 `$match` 里加 `{"gender": {"$exists": True}}` 或 `{"gender": {"$ne": None}}`。

### 2.3 坑三：`use_count` 与 `user_count` 名字不一致 —— 排序静默失效


你 `$group` 里起的名字是 `use_count`，`$sort` 里写的却是 `user_count`：

```python
{"$group": {..., "use_count": {"$sum": 1}, ...}},   # 定义的叫 use_count
{"$sort": {"user_count": -1}},                      # 排序的叫 user_count
```

同样**不报错**：`$sort` 对一个不存在的字段排序时，把所有文档的该字段视为「缺失」，全部相等 → 排序等于没排，顺序由管道自己决定（实测输出顺序还与组名相反）。

教训：**`$group` 之后能引用的字段，只有 `_id` 和你自己定义的累加器结果**，名字必须逐字符一致。建议起名后把 `$sort` 直接复制改名，避免手敲。

### 2.4 修正版（已在容器实测）


三处都修掉（`$gt` 补 `$`、数据补 `gender`、字段名统一为 `user_count`）：

```python
pipeline = [
    {"$match": {"age": {"$gt": 18}}},
    {
        "$group": {
            "_id": "$gender",
            "user_count": {"$sum": 1},
            "avg_age": {"$avg": "$age"},
        }
    },
    {"$sort": {"user_count": -1}},
]

for item in coll.aggregate(pipeline):
    print(item)
```

实测输出（数据快照见 2.0）：

```text
{'_id': 'M', 'user_count': 3, 'avg_age': 21.333333333333332}
{'_id': 'F', 'user_count': 2, 'avg_age': 24.5}
```

核对：M 组 guisan(19) + dave(20) + zhaoliu(25)，3 人平均 21.33；F 组 wangwu(24) + alice(25)，2 人平均 24.5。`$sort` 降序，人数多的 M 在前。✅

这版已写进练习脚本的 `use_pipeline()`。

## 3. 管道思维模型


事实上 `find` 能做的事，管道都有对应阶段，`find` 只是管道的一个「便捷子集」：

```python
# 这两条等价
coll.find({"age": {"$gt": 18}}).sort("age", -1).skip(0).limit(10)

coll.aggregate([
    {"$match": {"age": {"$gt": 18}}},
    {"$sort": {"age": -1}},
    {"$skip": 0},
    {"$limit": 10},
])
```

所以学习心智负担很小：**`$match` ↔ 查询条件，`$project` ↔ 投影，`$sort`/`$skip`/`$limit` ↔ 同名方法**。管道多出来的本事是 `$group`、`$unwind`、`$lookup` 这些会「改变文档数量或结构」的阶段。


管道里有三种长得一样的 `$`，0 基础最容易混，分开记：

| 写法 | 名字 | 出现在哪 | 含义 |
|---|---|---|---|
| `"$match"`、`"$group"` | **阶段名**（stage） | `pipeline` 列表的每个字典的**键** | 声明这一道工序做什么 |
| `{"$gt": 18}` | **查询操作符**（query operator） | `$match` 的条件里、`find()` 第一参数 | 比较条件：大于 / 包含 / 存在…… |
| `"$gender"`、`"$age"` | **字段路径引用**（field path） | `$group`、`$project`、`$unwind` 等**取值**的位置 | 「这条文档里 gender 字段的值」 |

一句话区分：**写在字典键上、带引号的 `$xxx` 是阶段名；条件值里的 `$xxx` 是操作符；取值位置的 `"$xxx"` 是字段引用**。坑一（`"gt"`）就是漏了操作符的 `$`，让 MongoDB 误以为你在做全等比较。

## 4. 逐段拆解这条管道

### 4.1 `$match`：筛选，等于 `find()` 的第一个参数


筛选：留下满足条件的文档，其余丢弃。写法和 `find()` 第一个参数**完全一样**，查询操作符全部通用：

```python
{"$match": {"age": {"$gt": 18}}}                      # 年龄 > 18
{"$match": {"city": {"$in": ["Beijing", "Shenzhen"]}}} # 城市在列表内
{"$match": {"email": {"$exists": True}}}               # 有 email 字段的
{"$match": {"$and": [{"age": {"$gte": 18}}, {"age": {"$lt": 25}}]}}  # 18 ≤ age < 25
```

常用查询操作符：`$eq`(等于，可不写) `$ne` `$gt` `$gte` `$lt` `$lte` `$in` `$nin` `$exists` `$and` `$or` `$not`。

**经验法则：`$match` 越靠前越好。** 它减少了后面所有阶段要处理的文档量，而且放在管道开头还能吃到索引（和 `find` 一样走索引查找）。
比如「先 `$limit` 再 `$match`」会先搬 100 条再做筛选；「先 `$match` 再 `$limit`」只搬满足条件的。

### 4.2 `$group`：分组统计，聚合的核心


`$group` 把多条文档**合并成一条**。固定结构是：

```text
{"$group": {
    "_id": <分组键>,          # 按什么分组
    "<新字段名>": {累加器: 表达式},   # 每组算出什么
}}
```

**`_id` 就是分组键**（对应 SQL 的 `GROUP BY gender`）：

```python
{"_id": "$gender"}                     # 按 gender 值分组（你的写法）
{"_id": None}                          # 不分组，全表算一个总数/平均数
{"_id": {"city": "$city", "g": "$gender"}}  # 多字段组合分组（GROUP BY city, gender）
```

**累加器**决定每组怎么算（对应 SQL 的 `COUNT()/AVG()/MAX()`）：

| 累加器 | 作用 | SQL 对应 |
|---|---|---|
| `{"$sum": 1}` | 每来一条 +1，**数人头** | `COUNT(*)` |
| `{"$sum": "$amount"}` | 把 amount 字段的值**加总** | `SUM(amount)` |
| `{"$avg": "$age"}` | 求平均 | `AVG(age)` |
| `{"$max": "$age"}` / `{"$min": ...}` | 最大 / 最小 | `MAX()` / `MIN()` |
| `{"$push": "$name"}` | 把每条的 name 收进数组 | 无对应（MySQL 要 GROUP_CONCAT） |
| `{"$addToSet": "$name"}` | 同上但自动去重 | `DISTINCT` 的感觉 |
| `{"$first": "$x"}` / `{"$last": "$x"}` | 组内第一条/最后一条的值 | 无对应 |

**最易混的一对**——`{"$sum": 1}` 与 `{"$sum": "$age"}`：

```python
"user_count": {"$sum": 1}     # 不看字段值，一条 +1 → 数人数
"total_age":  {"$sum": "$age"}  # 把每条的 age 加起来 → 求总和
```

数字 `1` 是常量「每条贡献 1」；`"$age"` 是字段引用「每条贡献它的 age 值」。`$avg`/`$max`/`$min` 里必须写字段引用，写常量没有意义。

**关键特性：`$group` 之后，文档只剩 `_id` + 你定义的累加器字段，其余原始字段全部消失。** 想在后面继续用 `name`、`city`？要么把它们也做成分组键的一部分，要么用 `$push` 收进数组。这就是为什么 `$sort` 只能排 `user_count`（见坑三）。

### 4.3 `$sort`：排序


调整顺序，`1` 升序、`-1` 降序，多个字段可同时指定（先按前者，相同再按后者）：

```python
{"$sort": {"user_count": -1}}                    # 人数降序
{"$sort": {"gender": 1, "user_count": -1}}       # 先按性别升序，同组内按人数降序
```

注意点：

- `$sort` 排的是**当前文档里存在的字段**。经过 `$group` 后原始字段没了（坑三）；排不存在的字段不报错、等于没排。
- 想排原始字段（如 `age`），把 `$sort` 放在 `$group` **之前**即可，顺序在管道里是自由的。
- 和 `find().sort()` 一样，`$sort` 之后紧跟 `$skip` / `$limit` 就是分页。

## 5. 常用阶段速查表


| 阶段 | 作用 | SQL 近似 | 备注 |
|---|---|---|---|
| `$match` | 筛选 | `WHERE` | 尽量放最前，能吃索引 |
| `$project` | 保留/排除/新增字段 | `SELECT 列` | 能写表达式算新字段 |
| `$group` | 分组统计 | `GROUP BY` | 之后只剩 `_id` + 累加器字段 |
| `$sort` | 排序 | `ORDER BY` | 排必须存在的字段 |
| `$limit` / `$skip` | 限量 / 跳过 | `LIMIT/OFFSET` | 常跟在 `$sort` 后 |
| `$count` | 计数（收尾用） | `COUNT(*)` | `{"$count": "总数"}` |
| `$unwind` | 数组展开成多条 | 无 | 一个订单 3 个商品 → 3 条 |
| `$lookup` | 关联其他集合 | `LEFT JOIN` | 结果放进数组字段 |
| `$addFields` / `$set` | 追加/覆盖字段，保留其余 | 无 | 比 `$project` 省心 |
| `$unset` | 删除字段 | 无 | |
| `$facet` | 一条管道分多路统计 | 无 | 结果是多个子数组 |
| `$replaceRoot` | 用子文档替换整条文档 | 无 | 嵌套文档提级时用 |
| `$sortByCount` | 按某字段分组计数并排序 | `GROUP BY + COUNT + ORDER BY` | `$group`+`$sort` 的快捷方式 |

前 4 个（match/project/group/sort）覆盖日常 80% 的场景，后几个遇到「数组」「跨集合」「一次多口径」再查这张表。

## 6. 进阶阶段实战（用 `practice.orders` 演示）

### 6.1 `$project`：裁剪字段 + 计算新字段


`$project` 的投影语法和 `find()` 第二个参数一样（`_id` 默认带上、1 包含 0 排除），但它还能**用表达式造新字段**——这是普通投影做不到的：

```python
pipeline = [
    {"$project": {"_id": 0, "name": 1, "age": 1,
                  "is_adult": {"$gte": ["$age", 18]},     # 条件 → True/False
                  "age_next_year": {"$add": ["$age", 1]},  # 算术
                 }},
    {"$sort": {"age": -1}},
]
```

实测输出：

```text
{'name': 'alice',   'age': 25, 'is_adult': True, 'age_next_year': 26}
{'name': 'zhaoliu', 'age': 25, 'is_adult': True, 'age_next_year': 26}
{'name': 'wangwu', 'age': 24, 'is_adult': True, 'age_next_year': 25}
{'name': 'dave',    'age': 20, 'is_adult': True, 'age_next_year': 21}
{'name': 'guisan',  'age': 19, 'is_adult': True, 'age_next_year': 20}
```

常用**表达式操作符**（注意：这些是「算值」的，不是 `$match` 里「比较」的，长得像但岗位不同）：`$add` `$subtract` `$multiply` `$divide` `$mod`（算术）、`$concat` `$toUpper`（字符串）、`$eq` `$ne` `$gt` `$gte` `$lt` `$lte` `$and` `$or` `$not`（条件，返回布尔）、`$cond`（if/else）、`$ifNull`（空值兜底）、`$dateToString`（日期格式化）。

顺带一提 `$count` 收尾（管到头了只想要个数）：

```python
[{"$match": {"age": {"$gt": 18}}}, {"$count": "people"}]
# 实测：[{'people': 5}]
```

### 6.2 `$unwind`：把数组展开成多条文档


`practice.orders` 每条订单的 `items` 是数组。想统计「每个商品 SKU 一共卖了几件」，必须先把数组摊平：

```python
pipeline = [
    {"$unwind": "$items"},                       # 每个订单的 items 数组展开
    {"$group": {"_id": "$items.sku",             # 展开后用点号引用数组内字段
                "total_qty": {"$sum": "$items.qty"}}},
    {"$sort": {"total_qty": -1}},
]
```

展开前后的对比（order_id=1004 一条变两条）：

```text
前: {'order_id': 1004, 'user': 'carol', 'items': [{'sku': 'A1', 'qty': 1}, {'sku': 'D4', 'qty': 3}]}
后: {'order_id': 1004, 'user': 'carol', 'items': {'sku': 'A1', 'qty': 1}}
    {'order_id': 1004, 'user': 'carol', 'items': {'sku': 'D4', 'qty': 3}}
```

实测统计结果：

```text
{'_id': 'A1', 'total_qty': 3}  {'_id': 'D4', 'total_qty': 3}
{'_id': 'F6', 'total_qty': 2}  {'_id': 'B2', 'total_qty': 1}
{'_id': 'C3', 'total_qty': 1}  {'_id': 'E5', 'total_qty': 1}
```

两个细节：

- 展开后 `items` 从**数组变成了单个对象**，所以后续用 `$items.sku`（点号访问嵌套字段）而不是 `$items.0.sku`；
- 字段不是数组时 `$unwind` 默认直接丢弃该文档；不想丢可加参数 `{"$unwind": {"path": "$tags", "preserveNullAndEmptyArrays": True}}`。顺带提醒：当时 `guisan` 的 `tags` 存成了字符串 `'cpp'`（不是数组），`$unwind` 对它就不好使——同一个集合里**字段类型也要一致**，这是无 schema 的代价。

### 6.3 `$lookup`：关联另一个集合（相当于 JOIN）


`orders.user` 存用户名，想带出买家的 `city`（留在 users 集合），就关联一下——相当于 `LEFT JOIN users ON orders.user = users.name`：

```python
pipeline = [
    {"$match": {"status": "paid"}},
    {"$lookup": {"from": "users",           # 被关联的集合
                 "localField": "user",       # 本集合的关联字段
                 "foreignField": "name",     # 对方集合的匹配字段
                 "as": "user_info"}},        # 匹配结果放进这个新字段（数组！）
    {"$project": {"_id": 0, "order_id": 1, "user": 1, "amount": 1,
                  "buyer_city": {"$arrayElemAt": ["$user_info.city", 0]}}},
    {"$sort": {"amount": -1}},
]
```

实测输出：

```text
{'order_id': 1006, 'user': 'erin', 'amount': 666.0}
{'order_id': 1001, 'user': 'alice', 'amount': 199.0, 'buyer_city': 'Beijing'}
{'order_id': 1004, 'user': 'carol', 'amount': 88.8}
{'order_id': 1002, 'user': 'bob',   'amount': 59.9}
```

两个必须知道的点：

- **`as` 的结果永远是数组**。匹配 1 条时是 `[匹配的那条]`，匹配不到时是 `[]`（所以 erin/bob/carol 的 `buyer_city` 缺失——他们已不在 users 集合里，`$lookup` 不会报错，给个空数组）。取第一条常用 `{"$arrayElemAt": ["$user_info.city", 0]}`，或再跟一个 `$unwind` 把数组摊开。
- `$lookup` 是内存里的逐条匹配，集合大了以后性能不如关系库 JOIN；实际业务里更常见做法是**冗余字段**（下单时直接把 city 写进订单）。

### 6.4 `$facet`：一次查询出多路统计结果


报表场景经常要「同一份数据算几个口径」：按城市分组计数、统计超龄人数……一个请求全要。`$facet` 让一条管道**分叉成多路**，各自独立跑，结果合并成一个文档：

```python
pipeline = [
    {"$facet": {
        "by_city": [                                  # 一路：按城市计数
            {"$group": {"_id": "$city", "n": {"$sum": 1}}},
            {"$sort": {"n": -1}},
        ],
        "over24": [                                    # 另一路：24 岁以上人数
            {"$match": {"age": {"$gt": 24}}},
            {"$count": "n"},
        ],
    }}
]
```

实测输出（一个文档装两路结果）：

```text
[{'by_city': [{'_id': None, 'n': 2}, {'_id': 'Shenzhen', 'n': 1},
              {'_id': 'Beijing', 'n': 1}, {'_id': 'beijing', 'n': 1}],
  'over24': [{'n': 2}]}]
```

这个输出顺便暴露两个真实数据问题，正好当练习素材：

- `_id: None` 两条——wangwu 和 zhaoliu 没有 city 字段（无 schema 的日常）；
- `'Beijing'` 与 `'beijing'` 分成了两组——MongoDB 分组/匹配**区分大小写**，脏数据会直接裂成多个组。想归一可以先 `$project` 里 `$toLower` 再 `$group`。

## 7. pymongo 侧的写法要点


```python
result = coll.aggregate(pipeline)     # 传 list[dict]；返回 CommandCursor
for item in result:                   # 惰性游标，迭代时才真正执行
    ...
```

- **返回值是游标**，不是 list。迭代时才逐批拉数据；要一次性拿全就 `list(coll.aggregate(pipeline))`。
- **大数据集加 `allowDiskUse`**：单阶段内存有约 100MB 上限，超了会报 `Exceeded memory limit`。练习数据无所谓，真跑大报表时写 `coll.aggregate(pipeline, allowDiskUse=True)`。
- **调试利器 `explain()`**：`coll.aggregate(pipeline).explain()` 返回执行计划，看是否命中索引（`IXSCAN` 走索引、`COLLSCAN` 全表扫）。
- 管道顺序自由，但**阶段顺序不同 = 语义不同**：`$match → $group` 是先筛再组；`$group → $match` 是组完再筛组（`$match` 里就得写 `user_count` 而不是 `age` 了）。写之前先在纸上把每一步「文档长什么样」画出来，比盯着 JSON 硬想清楚得多。

## 8. 0 基础常见坑清单


| # | 现象 | 原因 | 解法 |
|---|---|---|---|
| 1 | 不报错但结果为 0 条 | 操作符漏 `$`（`"gt"`），被当成全等比较的普通值 | 操作符一律 `$` 开头 |
| 2 | 结果只有一组、`_id: None` | 分组字段在文档里不存在，缺失统一算 `None` | `$match` 里 `$exists`/`$ne: None` 过滤，或补数据 |
| 3 | 排序不生效 | `$sort` 的字段名与 `$group` 起的名字不一致 / 字段在 `$group` 后已不存在 | 字段名逐字符一致；排原始字段就放到 `$group` 前 |
| 4 | `$group` 后取不到 `name` 等原字段 | `$group` 输出只剩 `_id` + 累加器字段 | 需要的字段进分组键或用 `$push` 收集 |
| 5 | `$unwind` 把文档弄丢了 | 字段不是数组（如 tags 存成字符串） | 数据写入时类型要统一；或 `preserveNullAndEmptyArrays` |
| 6 | `$lookup` 结果取不出值 | `as` 字段是**数组**，不是对象 | `$arrayElemAt` 取第 0 个，或接 `$unwind` |
| 7 | 分组值 `Beijing`/`beijing` 裂成两组 | MongoDB 匹配/分组区分大小写 | 分组前 `$toLower` 归一 |
| 8 | 单元测试/重复跑结果不对 | 聚合不改数据，但你的数据被练习脚本改过 | 统计前先看数据快照，或每次重建测试数据 |

最后补一个本文反复出现的主题：**MongoDB 大部分「字段不存在」场景都不报错，而是把缺失当 `None` 静默处理**（匹配不到、分成 None 组、排序视为相等）。这和 SQL 的 `NOT NULL` / 报错哲学完全相反，写管道时要多想一层「这个字段万一没有会怎样」。

## 9. SQL ↔ 聚合管道对照


| SQL | 聚合管道 |
|---|---|
| `WHERE age > 18` | `{"$match": {"age": {"$gt": 18}}}` |
| `GROUP BY gender` | `{"$group": {"_id": "$gender", ...}}` |
| `COUNT(*)` | `{"$sum": 1}` |
| `SUM(amount)` / `AVG(age)` | `{"$sum": "$amount"}` / `{"$avg": "$age"}` |
| `ORDER BY n DESC` | `{"$sort": {"n": -1}}` |
| `LIMIT 10 OFFSET 20` | `{"$skip": 20}, {"$limit": 10}` |
| `SELECT a, b` | `{"$project": {"a": 1, "b": 1}}` |
| `HAVING cnt > 2`（组完再筛） | `$group` 之后再放一个 `{"$match": {"cnt": {"$gt": 2}}}` |
| `LEFT JOIN users ...` | `{"$lookup": {...}}`（结果进数组） |
| 子查询 / 一句多口径 | `$facet` |

顺序也一一对应：`FROM/WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT` 就是 `集合/$match → $group → $match → $project → $sort → $limit`。把 SQL 直觉平移过来，再注意「文档流」这个心智模型即可。

## 10. 验证记录


以下结果全部于 2026-12-17 在 `mongo-practice` 容器（MongoDB 7.0.50）+ pymongo 4.20.3 实测：

- 坑一：`{"gt": 18}` 在 aggregate/find 均返回 0 条、不报错；`{"$gt": 18}` 返回 5 条。
- 坑二：无 `gender` 字段时 `$group` 输出 `[{'_id': None, 'use_count': 5, 'avg_age': 22.6}]`。
- 坑三：`use_count`/`user_count` 名字不一致时 `$sort` 不报错、顺序未按人数排。
- 修正版管道：`M` 组 3 人平均 21.33、`F` 组 2 人平均 24.5，M 在前。
- `$unwind`+`$group`：SKU 销量 A1=3、D4=3、F6=2、B2=1、C3=1、E5=1。
- `$lookup`：4 条 paid 订单，user 不在 users 集合的 3 条 `buyer_city` 缺失（`as` 数组为空）。
- `$project` 表达式：`is_adult`/`age_next_year` 计算正确；`$count` 返回 `{'people': 5}`。
- `$facet`：`by_city` 出现 `None`(2) 与 `Beijing`/`beijing` 分裂，`over24` 返回 2。
- 修正版 `use_pipeline()` 已加入练习脚本并跑通。

环境搭建与连接串说明见练习目录下的 [docker-compose.yml](../02_advanced/09_MongoDB操作/docker-compose.yml)；相关文档：[database-comparison.md](./database-comparison.md)（选型对比）、[redis-transactions.md](./redis-transactions.md)（Redis 事务，同为「服务端原子」思路的对照阅读）。
