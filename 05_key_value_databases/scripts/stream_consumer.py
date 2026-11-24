# Модуль для 3_3_stream_run.py. Streams: воркер у consumer group.
import os
import redis
import time

r = redis.Redis(host=os.getenv('REDIS_HOST', 'localhost'), port=6379, decode_responses=True)

STREAM = 'orders:stream'
GROUP  = 'order-processors'

def consume(worker_name: str):
    print(f"[{worker_name}] Запущено, чекаю замовлення...\n")

    while True:
        # Читаємо до 2 повідомлень, чекаємо до 3 секунд якщо черга порожня
        messages = r.xreadgroup(
            GROUP,
            worker_name,
            {STREAM: '>'},   # '>' = тільки нові, ще не взяті цією групою
            count=2,
            block=3000
        )

        if not messages:
            print(f"[{worker_name}] Нових замовлень немає, завершую роботу.")
            break
        
        # Команди Redix cli для отримання інофрмаціі про групи:
        #XINFO GROUPS orders:stream                       
        #XINFO CONSUMERS orders:stream order-processors   # воркери групи
        for stream_name, entries in messages:
            for msg_id, fields in entries:
                print(f"[{worker_name}] Обробляю: "
                      f"{fields['order_id']} — {fields['product']} "
                      f"({fields['amount']} грн.) від {fields['customer']}")

                # Імітуємо обробку замовлення
                time.sleep(0.2)

                # Підтверджуємо успішну обробку
                r.xack(STREAM, GROUP, msg_id)
                print(f"[{worker_name}] ✓ Підтверджено: {fields['order_id']}\n")
