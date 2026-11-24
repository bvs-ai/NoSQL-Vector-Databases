# Крок 3.1. Pub/Sub: підписник (термінал 1). Зупинка — Ctrl+C.
import os
import redis

r = redis.Redis(host=os.getenv('REDIS_HOST', 'localhost'), port=6379, decode_responses=True)

pubsub = r.pubsub()
pubsub.subscribe('notifications')

print("Підписник запущений. Очікую повідомлення з каналу 'notifications'...")
print("(Для зупинки натисніть Ctrl+C)\n")

for message in pubsub.listen():
    # Перше повідомлення — службове підтвердження підписки, пропускаємо
    if message['type'] == 'message':
        print(f"  [ОТРИМАНО] {message['data']}")
