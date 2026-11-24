# Крок 3.4. Воркер упав до XACK — що буде з його замовленнями? Перезапуск 3_3_stream_run.py
# цього не покаже (він починає з r.delete(STREAM) і стирає pending), тому окремий скрипт.
# Воркер узяв замовлення і «впав» до XACK. Що буде з цими замовленнями?
#   1) вони лишаються в стримі в статусі pending — не втрачені;
#   2) але XREADGROUP з '>' їх більше НЕ видає — '>' означає «ще не видані групі»;
#   3) забрати їх може інший воркер через XAUTOCLAIM (або XCLAIM), коли вони «простояли» досить довго.
import os
import time
import redis

r = redis.Redis(host=os.getenv('REDIS_HOST', 'localhost'), port=6379, decode_responses=True)

STREAM = 'orders:recovery'   # окремий стрим, щоб не чіпати orders:stream
GROUP  = 'order-processors'

r.delete(STREAM)
r.xgroup_create(STREAM, GROUP, id='0', mkstream=True)
for n in range(1, 5):
    r.xadd(STREAM, {'order_id': f'ORD-200{n}', 'amount': str(100 * n)})
print("Опубліковано 4 замовлення: ORD-2001 … ORD-2004\n")

def show_pending(title):
    summary = r.xpending(STREAM, GROUP)
    print(f"{title}: pending = {summary['pending']}")
    for p in r.xpending_range(STREAM, GROUP, min='-', max='+', count=10):
        print(f"    {p['message_id']}  власник={p['consumer']}  "
              f"видано разів={p['times_delivered']}")

# 1. worker-1 бере 2 замовлення і «падає» — XACK так і не надіслано.
taken = r.xreadgroup(GROUP, 'worker-1', {STREAM: '>'}, count=2)
for _, entries in taken:
    for msg_id, fields in entries:
        print(f"[worker-1] взяв {fields['order_id']} … і впав (без XACK)")
print()
show_pending("Після падіння worker-1")

# 2. worker-2 читає з '>' — отримує лише ті, що ще не видавались групі.
print()
got = r.xreadgroup(GROUP, 'worker-2', {STREAM: '>'}, count=10)
show_pending("Після старту worker-2")
print()
for _, entries in got:
    for msg_id, fields in entries:
        print(f"[worker-2] взяв на обробку {fields['order_id']} → обробив, XACK")
        r.xack(STREAM, GROUP, msg_id)
got = r.xreadgroup(GROUP, 'worker-2', {STREAM: '>'}, count=10)
print(f"[worker-2] ще раз '>': {got or 'порожньо'} — замовлення worker-1 повторно не видаються")
print()
show_pending("Після роботи worker-2")

# 3. Через min_idle_time worker-2 забирає «завислі» замовлення собі.
print("\nЧекаємо 2 с, потім XAUTOCLAIM min_idle_time=1000 мс…")
time.sleep(2)
# XAUTOCLAIM orders:recovery order-processors worker-2 1000 0-0
# Переглянути pending-список групи order-processors з початку (0-0), знайти повідомлення,
# що висять без підтвердження щонайменше 1000 мс, і перепризначити їх на worker-2.
next_id, claimed, deleted = r.xautoclaim(STREAM, GROUP, 'worker-2', min_idle_time=1000, start_id='0-0')
for msg_id, fields in claimed:
    print(f"[worker-2] перехопив {fields['order_id']}")
print();
show_pending("Після XAUTOCLAIM, до XACK (власник змінився, лічильник видач зріс)")
for msg_id, fields in claimed:
    r.xack(STREAM, GROUP, msg_id)
print()
show_pending("Після XACK")
print(f"Записів у стримі: {r.xlen(STREAM)} — XACK не видаляє повідомлення, лише знімає pending")
