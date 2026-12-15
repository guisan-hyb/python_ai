import pymysql
from pymysql.cursors import DictCursor

'''
create table user(
  id int primary key auto_increment,
  name varchar(50),
  age smallint,
  email varchar(50)
);
'''

# 1. 创建数据库连接对象
def init_db():
    conn = pymysql.connect(
        host='127.0.0.1',
        port=3306,
        user='root',
        password='root123456',
        database='practice',
        charset='utf8mb4'
    )

    return conn


def insert_user_info(conn, data):
    sql = '''
    INSERT INTO user(name, age, email)
    VALUES (%s, %s, %s)
    '''

    # 执行语句
    with conn.cursor() as cursor:
        cursor.execute(sql, data)
    # 提交事物
    conn.commit()

def update_user_info(conn, age, id):
    sql = '''
    UPDATE user
    SET age = %s
    WHERE id = %s
    '''

    with conn.cursor() as cursor:
        cursor.execute(sql, (age, id))
        rowcount = cursor.rowcount
    conn.commit()
    print(f'受影响行数: {rowcount}')

def delete_user_info(conn, id):
    sql = '''
    DELETE FROM user
    WHERE id = %s
    '''

    with conn.cursor() as cursor:
        cursor.execute(sql, (id,))
    conn.commit()


def fetch_one(conn):
    sql = '''
    SELECT *
    FROM user
    '''

    with conn.cursor() as cursor:
        cursor.execute(sql)
        row = cursor.fetchone()
        print(row)

def fetch_all(conn):
    sql = '''
    SELECT *
    FROM user
    '''

    with conn.cursor() as cursor:
        cursor.execute(sql)
        rows = cursor.fetchall()
        print(rows)

def fetch_many(conn, nums):
    sql = '''
    SELECT *
    FROM user
    '''

    with conn.cursor() as cursor:
        cursor.execute(sql)
        rows = cursor.fetchmany(nums)
        print(rows)

def fetch_one_loop(conn):
    sql = '''
    SELECT *
    FROM user
    '''

    with conn.cursor() as cursor:
        cursor.execute(sql)
        while True:
            row = cursor.fetchone()
            if not row:
                break
            print(row)


def sql_execute_dangerous(conn):
    # zs'or'1=1 是有危险的
    name = input('input your name...')
    sql = f"SELECT * FROM user WHERE name = '{name}'"

    with conn.cursor() as cursor:
        cursor.execute(sql)
        rows = cursor.fetchall()
        print(rows)


def commit_update(conn, age1, id1, age2, id2, raise_error=False):
    try:
        sql1 = 'UPDATE user SET age = %s WHERE id = %s'
        sql2 = 'UPDATE user SET age = %s WHERE id = %s'

        with conn.cursor() as cursor:
            cursor.execute(sql1, (age1, id1))
            if raise_error:
                raise Exception('出现异常')
            cursor.execute(sql2, (age2, id2))
        conn.commit()
        print('更新成功')
        return True
    except Exception as e:
        conn.rollback()
        print(f'更新失败: {e}')
        return False
    finally:
        print('执行完毕')


def execute_many(conn, data_list):
    sql = '''
    INSERT INTO user (name, age, email)
    VALUES (%s, %s, %s)
    '''
    with conn.cursor() as cursor:
        cursor.executemany(sql, data_list)
        rowcount = cursor.rowcount
    conn.commit()
    print(f'批量插入的行数: {rowcount}')




class UserDB:
    def __init__(self):
        self.conn = pymysql.connect(
            host='127.0.0.1',
            port=3306,
            user='root',
            password='root123456',
            database='practice',
            charset='utf8mb4'
        )

    def add_user(self, name, age, email):
        sql = '''
        INSERT INTO user(name, age, email)
        VALUES (%s, %s, %s)
        '''

        with self.conn.cursor() as cursor:
            cursor.execute(sql, (name, age, email))
            self.conn.commit()
            return cursor.lastrowid

    def get_user(self, uid):
        sql = '''
        SELECT * 
        FROM user
        WHERE id = %s
        '''

        with self.conn.cursor() as cursor:
            cursor.execute(sql,(uid,))
            return cursor.fetchone()

    def close(self):
        self.conn.close()



if __name__ == '__main__':
    conn = init_db()

    def fetch_by_email(email):
        with conn.cursor() as cursor:
            cursor.execute(
                'SELECT id, name, age, email FROM user WHERE email = %s',
                (email,)
            )
            return cursor.fetchone()

    def cleanup_test_rows():
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM user WHERE email LIKE 'pytest-%'")
        conn.commit()

    print('=== 清理旧测试数据 ===')
    cleanup_test_rows()

    print('=== 1. insert_user_info ===')
    insert_user_info(conn, ('pytest-a', 20, 'pytest-a@example.com'))
    row_a = fetch_by_email('pytest-a@example.com')
    assert row_a[1] == 'pytest-a' and row_a[2] == 20 and row_a[3] == 'pytest-a@example.com'
    print(f'插入成功: {row_a}')

    print('=== 2. update_user_info ===')
    update_user_info(conn, 21, row_a[0])
    row_a = fetch_by_email('pytest-a@example.com')
    assert row_a[2] == 21
    print(f'更新成功: {row_a}')

    print('=== 3. execute_many ===')
    execute_many(conn, [
        ('pytest-b', 22, 'pytest-b@example.com'),
        ('pytest-c', 23, 'pytest-c@example.com'),
        ('pytest-d', 24, 'pytest-d@example.com'),
    ])
    with conn.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM user WHERE email LIKE 'pytest-%'")
        test_count = cursor.fetchone()[0]
    assert test_count == 4
    print(f'批量插入后测试数据共 {test_count} 行')

    print('=== 4. commit_update 成功路径 ===')
    row_b = fetch_by_email('pytest-b@example.com')
    row_c = fetch_by_email('pytest-c@example.com')
    result = commit_update(conn, 30, row_a[0], 31, row_b[0], raise_error=False)
    assert result is True
    assert fetch_by_email('pytest-a@example.com')[2] == 30
    assert fetch_by_email('pytest-b@example.com')[2] == 31
    print(f'两条 UPDATE 均已提交: a.age={fetch_by_email("pytest-a@example.com")[2]}, b.age={fetch_by_email("pytest-b@example.com")[2]}')

    print('=== 5. commit_update 失败路径(回滚) ===')
    result = commit_update(conn, 99, row_a[0], 99, row_b[0], raise_error=True)
    assert result is False
    assert fetch_by_email('pytest-a@example.com')[2] == 30
    assert fetch_by_email('pytest-b@example.com')[2] == 31
    print('回滚成功: 两条 UPDATE 都未生效')

    print('=== 6. fetch 系列函数输出 ===')
    fetch_one(conn)
    fetch_all(conn)

    print('--- fetch_many(2) ---')
    fetch_many(conn, 2)

    print('--- fetch_one_loop ---')
    fetch_one_loop(conn)

    print('=== 7. UserDB ===')
    user_db = UserDB()
    new_id = user_db.add_user('pytest-db', 25, 'pytest-db@example.com')
    got_user = user_db.get_user(new_id)
    assert got_user[1] == 'pytest-db' and got_user[2] == 25 and got_user[3] == 'pytest-db@example.com'
    assert user_db.get_user(99999999) is None
    user_db.close()
    print(f'add_user 返回 id={new_id}, get_user 返回 {got_user}, 查询不存在返回 None')

    print('=== 8. delete_user_info 清理 ===')
    conn.commit()
    with conn.cursor() as cursor:
        cursor.execute("SELECT id FROM user WHERE email LIKE 'pytest-%'")
        test_ids = [row[0] for row in cursor.fetchall()]
    for uid in test_ids:
        delete_user_info(conn, uid)
    with conn.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM user WHERE email LIKE 'pytest-%'")
        assert cursor.fetchone()[0] == 0
    conn.close()
    print(f'已删除 {len(test_ids)} 行测试数据，全部测试通过')

