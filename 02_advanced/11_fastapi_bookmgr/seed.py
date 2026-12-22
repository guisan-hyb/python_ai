"""
种子数据脚本：初始化管理员/馆员/读者账号、图书分类、示例图书
用法：python seed.py
"""
import asyncio

from sqlalchemy import select

from database import AsyncSessionLocal, Base, engine
from models import BookDB, CategoryDB, UserDB, UserRole
from security import hash_password


async def seed() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        # ---- 1. 用户 ----
        if not (await db.execute(select(UserDB).where(UserDB.username == "admin"))).scalar_one_or_none():
            db.add_all([
                UserDB(username="admin", password_hash=hash_password("admin123456"),
                       real_name="系统管理员", email="admin@library.com", phone="13800000001",
                       role=UserRole.ADMIN),
                UserDB(username="librarian", password_hash=hash_password("lib123456"),
                       real_name="张馆员", email="librarian@library.com", phone="13800000002",
                       role=UserRole.LIBRARIAN),
                UserDB(username="reader01", password_hash=hash_password("reader123"),
                       real_name="李同学", email="reader01@library.com", phone="13800000003",
                       role=UserRole.READER),
            ])
            await db.commit()
            print("[seed] 已创建 admin / librarian / reader01 账号")
            print("        密码分别为 admin123456 / lib123456 / reader123")

        # ---- 2. 分类 ----
        cats = {
            "文学小说": "中外经典文学与畅销小说",
            "计算机技术": "编程语言、架构、人工智能等IT图书",
            "历史哲学": "历史、哲学与思想类著作",
            "经济管理": "经济学、管理学与商业实践",
            "少儿读物": "儿童文学与启蒙读物",
        }
        cat_ids = {}
        for name, desc in cats.items():
            row = (await db.execute(select(CategoryDB).where(CategoryDB.name == name))).scalar_one_or_none()
            if row is None:
                row = CategoryDB(name=name, description=desc)
                db.add(row)
                await db.flush()
            cat_ids[name] = row.id
        await db.commit()
        print("[seed] 分类就绪")

        # ---- 3. 示例图书 ----
        samples = [
            ("9787020002207", "红楼梦", "曹雪芹", "人民文学出版社", "2020-06-01", 88.0, "文学小说", 10),
            ("9787115428028", "Python编程：从入门到实践", "Eric Matthes", "人民邮电出版社", "2020-10-01", 89.0, "计算机技术", 15),
            ("9787111213826", "深入理解计算机系统", "Randal E. Bryant", "机械工业出版社", "2016-11-01", 139.0, "计算机技术", 8),
            ("9787302498883", "人类简史", "尤瓦尔·赫拉利", "中信出版社", "2017-02-01", 68.0, "历史哲学", 12),
            ("9787508684783", "经济学原理", "曼昆", "北京大学出版社", "2015-05-01", 79.0, "经济管理", 6),
            ("9787534263497", "小王子", "圣埃克苏佩里", "浙江文艺出版社", "2018-08-01", 39.8, "少儿读物", 20),
        ]
        for isbn, name, author, publisher, pub_date, price, cat, stock in samples:
            exists = (await db.execute(select(BookDB).where(BookDB.isbn == isbn))).scalar_one_or_none()
            if exists is None:
                db.add(BookDB(
                    isbn=isbn, name=name, author=author, publisher=publisher,
                    publish_date=pub_date, price=price,
                    category_id=cat_ids[cat],
                    total_stock=stock, available_stock=stock,
                    description=f"《{name}》示例馆藏数据",
                ))
        await db.commit()
        print("[seed] 示例图书就绪")

    # 显式释放连接池，避免解释器退出时的清理告警
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
    print("种子数据初始化完成")
