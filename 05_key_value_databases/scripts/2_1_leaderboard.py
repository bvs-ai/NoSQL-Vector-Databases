# Крок 2.1. Sorted Set як лідерборд онлайн-гри.
import os
import redis

r = redis.Redis(host=os.getenv('REDIS_HOST', 'localhost'), port=6379, decode_responses=True)

LEADERBOARD = 'game:leaderboard'

# Очищаємо старі дані якщо є
r.delete(LEADERBOARD)                       # DEL game:leaderboard

# Додаємо гравців з їхніми очками
r.zadd(LEADERBOARD, {                       # ZADD game:leaderboard 4850 alice 3210 bob ...
    'alice':   4850,
    'bob':     3210,
    'charlie': 5500,
    'diana':   4850,
    'eve':     6100,
})

print("=== Топ-3 гравця ===")
top3 = r.zrevrange(LEADERBOARD, 0, 2, withscores=True)   # ZREVRANGE game:leaderboard 0 2 WITHSCORES
for rank, (player, score) in enumerate(top3, start=1):
    print(f"{rank}. {player}: {int(score)} очок")

print()
print("=== Позиція кожного гравця ===")
for player in ['alice', 'bob', 'charlie', 'diana', 'eve']:
    rank = r.zrevrank(LEADERBOARD, player)  # ZREVRANK game:leaderboard alice (з 0)
    score = r.zscore(LEADERBOARD, player)   # ZSCORE game:leaderboard alice
    print(f"{player}: місце {rank + 1}, очок {int(score)}")

# Однакові очки. ZRANGE (за зростанням) ставить їх за алфавітом,
# ZREVRANGE (за спаданням) — у зворотному алфавітному порядку.
print()
print("=== Однакові очки (4850): порядок у ZRANGE і ZREVRANGE ===")
print("ZRANGE    :", r.zrangebyscore(LEADERBOARD, 4850, 4850))     # ZRANGEBYSCORE game:leaderboard 4850 4850
print("ZREVRANGE :", r.zrevrangebyscore(LEADERBOARD, 4850, 4850))  # ZREVRANGEBYSCORE game:leaderboard 4850 4850 - (max, min!)

print()
print("=== bob зіграв і набрав 5900 очок ===")
r.zadd(LEADERBOARD, {'bob': 5900}, xx=True)  # ZADD game:leaderboard XX 5900 bob — XX: тільки оновити, не додавати

print("Новий топ-5:")
all_players = r.zrevrange(LEADERBOARD, 0, -1, withscores=True)   # ZREVRANGE game:leaderboard 0 -1 WITHSCORES
for rank, (player, score) in enumerate(all_players, start=1):
    print(f"{rank}. {player}: {int(score)}")

print()
print("=== Гравці з очками від 4000 до 5500 ===")
mid_range = r.zrangebyscore(LEADERBOARD, 4000, 5500, withscores=True)   # ZRANGEBYSCORE game:leaderboard 4000 5500 WITHSCORES
for player, score in mid_range:
    print(f"{player}: {int(score)}")
