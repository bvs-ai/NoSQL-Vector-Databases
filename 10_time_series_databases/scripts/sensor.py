"""Частина 1.3. Симулятор трьох датчиків температури — пише ОДНІ Й ТІ САМІ точки в обидві бази.

Запуск у контейнері:  ./demo.sh sensor     (логи: ./demo.sh sensor-logs, стоп: ./demo.sh sensor-stop)
Кожні 2 с — пачка рядків Line Protocol з однаковими мітками часу:
  temperature,location=room-A|B|C celsius=…  — нормальний розподіл навколо 22 / 19 / 25 °C;
  раз на 10 ітерацій (~20 с) — додаткова точка ~35 °C у room-A (стрибок; час = now + 1 нс,
  інакше вона перезаписала б звичайну точку room-A з тим самим часом).
Одна пачка — два HTTP-запити:
  InfluxDB 2: POST /api/v2/write?org=myorg&bucket=metrics      (Authorization: Token …)
  InfluxDB 3: POST /api/v3/write_lp?db=metrics&no_sync=true    (Authorization: Bearer …)
no_sync=true — InfluxDB 3 відповідає, не чекаючи запису WAL на диск (~2 мс замість ~1 с).
Лише стандартна бібліотека Python — бібліотеки-клієнти не потрібні.
"""
import os, random, time, urllib.request
from itertools import count

V2 = (os.environ.get("INFLUX2_URL", "http://localhost:8086") + "/api/v2/write?org=myorg&bucket=metrics&precision=ns",
      "Token " + os.environ.get("INFLUX2_TOKEN", "mytoken-change-me-in-production"))
V3 = (os.environ.get("INFLUX3_URL", "http://localhost:8181") + "/api/v3/write_lp?db=metrics&precision=nanosecond&no_sync=true",
      "Bearer " + os.environ.get("INFLUX3_TOKEN", "apiv3_mytoken-change-me-in-production"))

sensors = [("room-A", 22.0), ("room-B", 19.0), ("room-C", 25.0)]


def write(target, body):
    url, auth = target
    req = urllib.request.Request(url, data=body, method="POST", headers={"Authorization": auth})
    urllib.request.urlopen(req, timeout=10).read()


try:
    for i in count():
        now = time.time_ns()
        lines = [f"temperature,location={s} celsius={random.normalvariate(b, 1.5)} {now}" for s, b in sensors]
        if i % 10 == 0:
            lines.append(f"temperature,location=room-A celsius={random.normalvariate(35.0, 0.5)} {now + 1}")
            print("Spike in room-A!")
        body = "\n".join(lines).encode()
        write(V2, body)
        write(V3, body)
        print(f"Written batch{i}: {len(lines)} lines → v2 + v3", flush=True)
        time.sleep(2)
except KeyboardInterrupt:
    print("Done")
