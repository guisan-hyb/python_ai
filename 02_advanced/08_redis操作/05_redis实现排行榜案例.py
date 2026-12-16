import random
import redis

pool = redis.ConnectionPool(
        host = '127.0.0.1',
        port = 6379,
        db = 0,
        max_connections = 50,
        decode_responses = True,
        password = 'redis123456'
    )

r = redis.Redis(connection_pool=pool)
print(r.ping())


class Leaderboard:
    def __init__(self, key):
        # self.key存储集合名字
        self.key = key

    def add_score(self, player, score):
        # 向集合中添加用户和得分
        r.zadd(self.key,{player:score})

    def get_top(self, n = 10):
        # 获取key集合中，前n个用户
        return r.zrevrange(self.key, 0, n-1, withscores=True)

    def get_rank(self, player):
        # 获取player对应的排名，如果排名为空则返回None否则返回rank+1
        # rank是从0开始，所以+1
        rank = r.zrevrank(self.key, player)
        return rank+1 if rank is not None else None

    def get_nearby(self, player, range_count = 2):
        rank = r.zrevrank(self.key,player)
        if rank is None:
            return []

        # 获取0或者rank-range_count的最大值，防止负数越界
        # start作为当前玩家能看到的前range_count名用户
        start = max(0,rank-range_count)
        # 当前玩家能看到的后面range_count名用户
        end = rank + range_count
        return r.zrevrange(self.key,start,end,withscores=True)


if __name__ == '__main__':
    # 模拟游戏排行
    lb = Leaderboard('game:score')
    # 添加玩家分数
    players = ['Zack','Ray','Charlies','David','Eve']
    random.seed(5)
    for p in players:
        lb.add_score(p,random.randint(100,1000))

    print(f'The Top 3: ')
    # enumerate(lb.get_top(3),1)表示每个元素和数字拼接，数字从1开始
    for rank, (player, score) in enumerate(lb.get_top(3), 1):
        print(f"{rank}: {player}: {score}分")

    print(f'Zack的排名: {lb.get_rank('Zack')}')
    print(f'Zack附近的玩家:\n')
    for player,score in lb.get_nearby('Zack'):
        print(f' {player}: {int(score)} 分')

    