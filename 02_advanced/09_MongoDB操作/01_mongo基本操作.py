'''
演示mongodb的连接，数据读取，关闭等操作
'''

from pymongo import MongoClient

def init_mongo():
    # 连接本地默认端口 MongoDB
    client = MongoClient("mongodb://root:root123456@127.0.0.1:27017")

    '''
    # 一旦想带上库名，就显式声明认证库，避免以后踩坑
    client = MongoClient("mongodb://root:root123456@127.0.0.1:27017/practice?authSource=admin")
    '''

    # 查询所有数据库
    db_list = client.list_database_names()
    print('当前所有数据库: ', db_list)

    return client

def use_db_coll(client):
    # 选择数据库
    db = client['practice']
    # 选择集合
    coll = db['users']
    # 查看所有集合
    coll_names = db.list_collection_names()
    print(f'查看所有集合为: {coll_names}')

def insert_data(client):
    # 选择数据库
    db = client['practice']
    # 选择集合
    coll = db['users']

    # 文档数据(Python 字典格式）
    user = {
        'name':'guisan',
        'age': 19,
        'email':'test@example.com',
        'city':'beijing',
        'tags':'cpp'
    }

    # 插入单条数据
    res = coll.insert_one(user)
    print('新增文档ID: ', res.inserted_id)

def insert_many(client):
    db = client['practice']
    coll = db['users']
    user_list = [
        {"name":"lisi", "age":21, "email":"lisi@lisi.com"},
        {"name":"wangwu","age":23, "email":"wangwu@wangwu.com"},
        {"name":"zhaoliu","age":25,"eamil":"zhaoliu@zhaoliu.com"},
    ]
    # 批量插入
    res = coll.insert_many(user_list)
    print('批量新增ID列表： ', res.inserted_ids)

def find(client):
    db = client['practice']
    coll = db['users']
    data = coll.find({"name":"guisan"})
    print(f'单条查询信息: {data}')

    # 查找所有人信息
    all_data = coll.find()
    for item in all_data:
        print(item)

    print(f'年龄大于21岁用户信息:\n')
    # 查找年龄大于等于21岁用户
    filter_data = coll.find({'age':{'$gte':21}})
    for item in filter_data:
        print(item)

def find_fields(client):
    db = client['practice']
    coll = db['users']
    data = coll.find({}, {'name':1, 'age':1, '_id':1}) # 只返回 name、age 字段，隐藏默认 _id
    # 'field':0 -> 不返回该字段 ; 'field': 1 ->返回该字段

    for item in data:
        print(item)

def find_by_page(client, page):
    db = client['practice']
    coll = db['users']
    # sort：1升序，-1降序；skip：跳过条数；limit：限制条数
    # 年龄倒序，分页查询（第一页，每页10条）
    page_data = coll.find().sort("age", -1).skip(0).limit(10)

    # page_data = coll.find().sort('age',-1).skip((page-1)*3).limit(3)
    #  跳过 (page-1)*3 条，每页3条

    for item in page_data:
        print(item)
    
def update_data(client):
    db = client['practice']
    coll = db['users']
    res = coll.update_one({'name':'guisan'}, {"$set": {'age':18}})
    print(f'匹配 {res.matched_count} 条，实际修改 {res.modified_count} 条')

def update_many(client):
    # 将所有25岁以下用户年龄统一加1
    db = client['practice']
    coll = db['users']
    res = coll.update_many({'age':{'$lt':25}}, {"$inc":{'age':1}}) # $inc 数值自增操作符
    print(f'批量更新的条数: {res.modified_count}')

def delete_one(client):
    db = client['practice']
    coll = db['users']
    res = coll.delete_one({'name':'lisi'})
    print('删除条数', res.deleted_count)

def delete_many(client):
    db = client['practice']
    coll = db['users']
    res = coll.delete_many(
        {'age':{'$gt':25}}
    )
    print(f'批量删除的条数: {res.deleted_count}')

def use_pipeline(client):
    db = client['practice']
    coll = db['users']

    # 定义聚合管道：文档依次流过每个阶段，每个阶段做一件事
    pipeline = [
        # 第一步，筛选18岁以上的用户
        # 注意：操作符必须带 $，写成 "gt" 不报错，但会被当成普通值做全等比较，永远匹配不到
        {"$match": {"age": {"$gt": 18}}},
        # 第二步，按性别分组聚合
        {
            "$group": {
                "_id": "$gender",            # 分组字段："$字段名" 表示取文档里该字段的值
                "user_count": {"$sum": 1},   # 统计人数：每来一条 +1
                "avg_age": {"$avg": "$age"}  # 计算平均年龄：对 age 字段的值求平均
            }
        },
        # 第三步，按人数降序（字段名必须与 $group 里起的名字一致）
        {"$sort": {"user_count": -1}},
    ]

    # 执行聚合查询，返回游标
    result = coll.aggregate(pipeline)
    for item in result:
        print('聚合结果: ', item)

if __name__ == '__main__':
    client = init_mongo()

    # use_db_coll(client)
    # insert_data(client)
    # insert_many(client)
    # find(client)
    # find_fields(client)
    # find_by_page(client,1)
    # update_data(client)
    # update_many(client)
    # delete_one(client)
    # delete_many(client)
    use_pipeline(client)
