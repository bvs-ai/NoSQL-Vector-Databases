# Крок 1.4. Питання: чому INCR атомарна? Що буде, якщо кілька клієнтів одночасно
# рахують через GET → +1 → SET? Відповідь цифрами.
# 10 потоків × 1000 збільшень лічильника двома способами:
#   GET → +1 → SET (три окремі команди)  vs  INCR (одна атомарна команда).
import os
import threading
import redis

r = redis.Redis(host=os.getenv('REDIS_HOST', 'localhost'), port=6379, decode_responses=True)

THREADS, STEPS = 10, 1000
EXPECTED = THREADS * STEPS

def get_plus_set():
    for _ in range(STEPS):
        value = int(r.get('race:naive'))
        r.set('race:naive', value + 1)      # між GET і SET встигає «вклинитися» інший потік

def incr():
    for _ in range(STEPS):
        r.incr('race:atomic')

for key, worker in [('race:naive', get_plus_set), ('race:atomic', incr)]:
    r.set(key, 0)
    threads = [threading.Thread(target=worker) for _ in range(THREADS)]
    for t in threads: t.start()
    for t in threads: t.join()
    got = int(r.get(key))
    print(f"{worker.__name__:13} очікували {EXPECTED:,}, отримали {got:,}  (втрачено {EXPECTED - got:,})")
