# Крок 3.3. Streams: продюсер і два воркери в одному процесі (потоки).
# Код продюсера і воркера — у модулях stream_producer.py і stream_consumer.py (без номера: їх імпортують, а не запускають).
import os
import redis
import threading
import time

from stream_producer import produce
from stream_consumer import consume

r = redis.Redis(host=os.getenv('REDIS_HOST', 'localhost'), port=6379, decode_responses=True)

STREAM = 'orders:stream'
GROUP  = 'order-processors'

# Очищаємо стрим якщо запускаємо повторно
# (разом зі стримом зникають consumer group і всі pending-повідомлення)
r.delete(STREAM)

# Створюємо Consumer Group
try:
    r.xgroup_create(STREAM, GROUP, id='0', mkstream=True)
    print(f"Consumer Group '{GROUP}' створено.\n")
except redis.exceptions.ResponseError as e:
    if 'BUSYGROUP' in str(e):
        print(f"Consumer Group '{GROUP}' вже існує.\n")

# Запускаємо продюсера і двох воркерів паралельно
t_producer  = threading.Thread(target=produce)
t_worker_1  = threading.Thread(target=consume, args=('worker-1',))
t_worker_2  = threading.Thread(target=consume, args=('worker-2',))

t_producer.start()
time.sleep(0.5)  # Даємо продюсеру опублікувати перші замовлення

t_worker_1.start()
t_worker_2.start()

t_producer.join()
t_worker_1.join()
t_worker_2.join()

# Фінальна перевірка
print("=" * 50)
pending_info = r.xpending(STREAM, GROUP)
print(f"Необроблених (pending) замовлень: {pending_info['pending']}")

stream_info = r.xinfo_stream(STREAM)
print(f"Всього замовлень у стримі: {stream_info['length']}")

if pending_info['pending'] == 0:
    print("\nВсі замовлення успішно оброблено!")
