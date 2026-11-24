# Крок 4.1. Клієнт через Sentinel: пише в master, читає з репліки, переживає failover.
# Запуск — усередині мережі redis-net (контейнер sentinel-py):
#   docker exec -it sentinel-py python /scripts/4_1_sentinel_client.py
from redis.sentinel import Sentinel
import time

# Список Sentinel-процесів. У мережі Docker КОЖЕН слухає 26379
# (не 26380/26381: такі порти були б лише на хості; усередині мережі — тільки 26379).
sentinels = [
    ('sentinel-1', 26379),
    ('sentinel-2', 26379),
    ('sentinel-3', 26379),
]

sentinel = Sentinel(sentinels, socket_timeout=0.5)

# Клієнт для мастера (запис)
master = sentinel.master_for('mymaster', socket_timeout=0.5, decode_responses=True)

# Клієнт для репліки (читання)
replica = sentinel.slave_for('mymaster', socket_timeout=0.5, decode_responses=True)

print("Master зараз:", sentinel.discover_master('mymaster'))
print("Пишемо в мастер, читаємо з репліки:\n")

master.set('product:price', '1499')
time.sleep(0.1)  # Невелика пауза для реплікації

value = replica.get('product:price')
print(f"  product:price = {value}")

# Демонструємо автоматичне перепідключення
print("\nЗаписуємо дані щосекунди (спробуйте зупинити мастер):\n")
for i in range(30):   # 30 с: failover триває ~7–8 с — встигнемо побачити і помилку, і відновлення
    try:
        master.set('counter', i)
        current = master.get('counter')
        print(f"  {time.strftime('%H:%M:%S')} counter = {current}  ✓  master={sentinel.discover_master('mymaster')}")
    except Exception as e:
        print(f"  {time.strftime('%H:%M:%S')} Помилка: {type(e).__name__}: {e} — Sentinel шукає нового мастера...")
    time.sleep(1)
