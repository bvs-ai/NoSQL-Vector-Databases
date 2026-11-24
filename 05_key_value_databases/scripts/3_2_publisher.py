# Крок 3.2. Pub/Sub: видавець (термінал 2).
import os
import redis
import time

r = redis.Redis(host=os.getenv('REDIS_HOST', 'localhost'), port=6379, decode_responses=True)

messages = [
    'Нове замовлення #1001 від користувача alice',
    'Платіж по замовленню #1001 підтверджено',
    'Замовлення #1001 передано в доставку',
]

print("Публікую повідомлення в канал 'notifications'...\n")
for msg in messages:
    subscribers_count = r.publish('notifications', msg)
    print(f"  [НАДІСЛАНО] {msg}")
    print(f"             → доставлено {subscribers_count} підписникам")
    time.sleep(1)
