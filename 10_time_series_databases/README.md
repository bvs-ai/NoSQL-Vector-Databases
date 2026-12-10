# Лекція 10. Практика: бази даних часових рядів — InfluxDB 2 і InfluxDB 3 поруч

Конспект описує класичну TSDB — InfluxDB 2: індекс серій, стиснення TSM (Gorilla), мова Flux, Tasks.
Актуальна версія — InfluxDB 3: стовпцеве сховище Parquet, SQL, індексу серій немає. На стенді
працюють **обидві**, і симулятор пише в них ті самі точки, тому результати можна порівнювати напряму.

| Частина | Версія | Чому |
| --- | --- | --- |
| 1. Line Protocol, кардинальність | **v2 · Flux** (+ контрольний замір на v3) | індекс серій |
| 2. Запити й часові вікна | **v3 · SQL** (2.1 — Flux і SQL поруч) | SQL знайомий |
| 3. Grafana | **v3 · SQL** | простіші панелі |
| 4. Downsampling | **v2 · Flux** (Task) | як у конспекті |
| Бонус: стиснення | v2 і v3 поруч | різні формати |

Як не заплутатися: `./demo.sh flux <файл>` завжди йде в InfluxDB 2 (файли в `scripts/v2/`),
`./demo.sh sql <файл>` — в InfluxDB 3 (`scripts/v3/`). Файли в корені `scripts/` (`*.lp`, `sensor.py`,
`b_compression.py`) пишуть в обидві бази. Кожна команда `./demo.sh` спершу друкує справжню команду
`docker` (рядок з `$`): `mix-influxdb2` — InfluxDB 2, `mix-influxdb3` — InfluxDB 3.

Python на хості не потрібен (скрипти працюють у контейнері `python:3.12-slim`, лише стандартна
бібліотека). Інтернет — лише для першого `docker pull`. На Windows — WSL або Git Bash. Вивід **не
детермінований**: симулятор пише випадкові температури. Реальні виводи нижче — з прогону 10.12.2026
з нуля (InfluxDB 2.7.12, InfluxDB 3.12.3 Core, Grafana 12.2.1), час — UTC, таблиці скорочено.

| Файл | Крок | Статус |
| --- | --- | --- |
| `scripts/1_1_first_points.lp`, `v2/1_1_check.flux`, `v3/1_1_check.sql` | 1.1 перші точки | основне |
| `scripts/1_2_*.lp`, `v2/1_2_tag_values.flux`, `v2/1_2_series_count.flux` | 1.2 кардинальність (v2) | основне |
| `scripts/sensor.py` | 1.3 симулятор датчиків | основне |
| `v2/2_1_mean_vs_max.flux`, `v3/2_1_mean_vs_max.sql` | 2.1 mean і max по 30 с | основне |
| `v3/2_2_*.sql`, `v3/2_3_anomalies.sql`, `v3/2_4_by_sensor.sql` | 2.2–2.4 вікна, аномалії, датчики | основне |
| `grafana/3_*.sql`, `grafana/grafana_setup.py`, `grafana/provisioning/` | 3 Grafana | основне |
| `grafana/grafana_query.py` (`./demo.sh gq`) | 3 запит панелі через Grafana в терміналі | **бонус** |
| `v2/4_*.flux` | 4 downsampling через Task | основне |
| `v2/2_2_tumbling.flux`, `v2/2_2_sliding.flux` | 2.2 ті самі вікна на Flux (v2) | **бонус** |
| `v2/last_sensor_points.flux` | останні 20 точок, що зберіг `sensor.py` (v2) | **бонус** |
| `scripts/b_compression.py` | байтів на точку: TSM проти Parquet | **бонус** |

| Бонус | Про що | Кому |
| --- | --- | --- |
| `v2/last_sensor_points.flux` | що саме записав `sensor.py`: сирі точки (1.3) | хто хоче побачити дані до агрегації |
| `v2/2_2_tumbling.flux`, `v2/2_2_sliding.flux` | ті самі вікна 2.2 на Flux | хто працюватиме з InfluxDB 2 |
| `b_compression.py` | скільки місця займає точка в InfluxDB 2 і InfluxDB 3 | хто хоче перевірити «стиснення 12:1» |

Бонуси — за бажанням: `last_sensor_points` і Flux-версії 2.2 — поруч з 1.3 і 2.2, `b_compression` — наприкінці.

---

## Запуск

```bash
./demo.sh up          # InfluxDB 2 + InfluxDB 3 + Grafana; ~6 с
./demo.sh status      # контейнери й пам'ять
```

```
NAME            STATUS                   PORTS
mix-grafana     Up 6 seconds (healthy)   0.0.0.0:3000->3000/tcp
mix-influxdb2   Up 6 seconds (healthy)   0.0.0.0:8086->8086/tcp
mix-influxdb3   Up 6 seconds (healthy)   0.0.0.0:8181->8181/tcp

NAME            MEM USAGE / LIMIT
mix-influxdb2   47.67MiB / 768MiB
mix-influxdb3   32.38MiB / 768MiB
mix-grafana     97.3MiB / 512MiB
```

| Що | Чому |
| --- | --- |
| InfluxDB 2: `http://localhost:8086` (UI, `admin` / `adminpassword`), токен `mytoken-change-me-in-production` | вбудований UI: Data Explorer → Script Editor для Flux |
| InfluxDB 3: `http://localhost:8181` (лише API), токен `apiv3_mytoken-change-me-in-production` (`admin-token.json`) | токени фіксовані для навчання; у production їх генерують і тримають у секретах |
| Grafana: `http://localhost:3000` (`admin` / `admin`) | обидва data source підключаються самі під час старту |
| `mem_limit`, кеш InfluxDB 2 ≤ 256 МБ, `--exec-mem-pool-size=256MB` в InfluxDB 3 | стенд для ноутбука: увесь стек — ~300–450 МБ |
| InfluxDB 3: `--gen1-duration=1m`, `--wal-snapshot-size=10` | дані з WAL потрапляють у Parquet за ~10–20 с, а не за ~10 хв (бонус) |
| InfluxDB 2: `INFLUXD_STORAGE_CACHE_SNAPSHOT_WRITE_COLD_DURATION=10s` | кеш скидається в TSM-файл після 10 с тиші, а не 10 хв (бонус) |

---

## Частина 1. Line Protocol і кардинальність

### 1.1 — перші точки · обидві бази

```bash
./demo.sh lp 1_1_first_points.lp      # 5 рядків — в InfluxDB 2 і в InfluxDB 3
./demo.sh flux 1_1_check.flux         # v2 · Flux
./demo.sh sql 1_1_check.sql           # v3 · SQL
```

```
_time                           host    region   load  usage_percent    ← Flux (v2), після pivot
2026-12-10T16:02:34.420234355Z  web-01  eu-west  2.1   78.1
2026-12-10T16:02:34.420234355Z  web-02  eu-west  0.9   55.1

| host   | load | region  | time                          | usage_percent |   ← SQL (v3), точка — рядок таблиці
| web-01 | 2.1  | eu-west | 2026-12-10T16:02:34.487702528 | 78.1          |
| web-02 | 0.9  | eu-west | 2026-12-10T16:02:34.487702528 | 55.1          |
```

**Рядків `cpu` було три, а для `web-01` лишилась одна точка — 78.1, а не 72.3 — в обох версіях.**
У рядках немає мітки часу, тож усі рядки запиту отримали однаковий час сервера. Точка = серія + час;
та сама серія з тим самим часом не додається, а перезаписує попередню.

InfluxDB 2 зберігає кожне поле окремим рядом (ключ у TSM = серія + поле), тож без `pivot` Flux повернув би
окрему таблицю на кожне поле кожного хоста (2 × 2 = 4). `pivot` збирає поля одного моменту в один рядок,
`group()` зливає таблиці хостів в одну — і відповідь v2 виглядає як рядок таблиці v3. `range(start: -1h)`:
якщо від запису минуло більше години, Flux поверне порожньо — повторіть `./demo.sh lp 1_1_first_points.lp`.

### 1.2 — кардинальність: `user_id` у тезі, потім у полі · v2 · Flux

```bash
./demo.sh lp 1_2_bad_schema.lp          # user_id — ТЕГ
./demo.sh flux 1_2_tag_values.flux      # значення тега user_id
./demo.sh flux 1_2_series_count.flux    # кількість серій
./demo.sh lp 1_2_good_schema.lp         # user_id — ПОЛЕ (v3 відповість 400 — див. нижче)
./demo.sh flux 1_2_tag_values.flux
./demo.sh flux 1_2_series_count.flux
```

| Крок | Значення тега `user_id` | Серій (`influxdb.cardinality`) |
| --- | --- | --- |
| `user_id` у тезі | u-00001 … u-00005 | 5 |
| після «виправлення» — `user_id` у полі | ті самі 5 | **7** |

Кожне нове значення тега — нова серія, а InfluxDB 2 тримає індекс усіх серій. `user_id` з мільйонами
значень — мільйони серій, і індекс першим упирається в пам'ять. Після виправлення серій стало 7:
**старі п'ять серій нікуди не ділися — схема змінюється тільки для нових даних.**

Друга команда `lp` в InfluxDB 3 дає `400 Bad Request … invalid column type for column 'user_id',
expected tag, got field`: у v3 тип колонки фіксує перший запис, і змінити тег на поле в тій самій
таблиці не можна (в InfluxDB 2 можна).

### 1.3 — `sensor.py`: дані течуть в обидві бази

```bash
./demo.sh sensor
./demo.sh sensor-logs 4
```

```
mix-sensor  | Written batch2: 3 lines → v2 + v3
mix-sensor  | Written batch3: 3 lines → v2 + v3
```

Кожні 2 с — по точці на `room-A/B/C` (навколо 22 / 19 / 25 °C), раз на ~20 с — додаткова точка ~35 °C
у `room-A`. Одна пачка рядків з однаковими мітками часу йде двома HTTP-запитами: в InfluxDB 2 і в
InfluxDB 3. **Нехай симулятор працює ≥ 15 хв перед частиною 2.** Ручні точки з 1.1 мали тег `sensor`,
симулятор пише `location` — далі це дасть зайвий рядок з порожнім `location`.

> **Бонус:** що саме зберіглось — останні 20 точок усіх датчиків (v2 · Flux).

```bash
./demo.sh flux last_sensor_points.flux
```

```
                    _time:time                  _value:float         location:string
2026-12-10T15:57:37.464888700Z            21.208768702105317                  room-A
2026-12-10T15:57:37.464888700Z            19.652850872568195                  room-B
2026-12-10T15:57:37.464888700Z            27.952734900816015                  room-C
...
2026-12-10T15:57:31.441140662Z             34.66443470897385                  room-A   ← стрибок, now + 1 нс
2026-12-10T15:57:31.441140661Z             24.08133632690262                  room-A
2026-12-10T15:57:31.441140661Z            20.293298968226416                  room-B
```

Кожні 2 с — пачка з трьох точок з однаковим `_time`, по одній на кімнату: серії різні, тож перезапису
немає. Стрибок `room-A` — на 1 нс пізніше за звичайну точку. `group()` у скрипті зливає три серії в одну
таблицю — без нього `limit(n: 20)` дав би по 20 точок на кожну кімнату.

---

## Частина 2. Запити й часові вікна · v3 · SQL

### 2.1 — mean і max по 30 с: Flux і SQL поруч

```bash
./demo.sh flux 2_1_mean_vs_max.flux    # v2 · Flux
./demo.sh sql 2_1_mean_vs_max.sql      # v3 · SQL — ті самі кроки
```

| Крок | Flux | SQL |
| --- | --- | --- |
| джерело | `from(bucket: "metrics")` | `FROM temperature` |
| час | `\|> range(start: -5m)` | `WHERE time >= now() - INTERVAL '5 minutes'` |
| фільтр | `\|> filter(fn: (r) => r.location == "room-A")` | `AND location = 'room-A'` |
| вікна | `\|> aggregateWindow(every: 30s, fn: mean)` | `GROUP BY date_bin(INTERVAL '30 seconds', time)` + `avg()` |

```
max    mean   points  window_start                ← Flux (колонки в алфавітному порядку)
35.13  23.3   13      2026-12-10T15:57:36.521163292Z   ← неповне перше вікно: мітка = початок range
34.49  22.82  16      2026-12-10T15:58:00Z
35.23  23.6   17      2026-12-10T15:58:30Z
34.04  22.97  16      2026-12-10T15:59:00Z

| window_start        | mean  | max   | points |   ← SQL
| 2026-12-10T15:57:30 | 23.3  | 35.13 | 13     |
| 2026-12-10T15:58:00 | 22.82 | 34.49 | 16     |
| 2026-12-10T15:58:30 | 23.6  | 35.23 | 17     |
| 2026-12-10T15:59:00 | 22.97 | 34.04 | 16     |
```

Ті самі точки — ті самі числа. Стрибок буває раз на ~20 с, тож **він є в кожному 30-секундному вікні:
`max` ~35, а `mean` ~23 — середнє пік не показує**. `date_bin` ставить мітку на **початок** вікна,
`aggregateWindow` типово — на кінець; у Flux-файлі стоїть `timeSrc: "_start"`, щоб мітки збіглися.
У Flux `|>` передає таблиці від кроку до кроку; у SQL ті самі кроки — частини одного `SELECT`.
Перше вікно неповне (`now() - 5m` не потрапляє на межу 30 с): числа ті самі, але Flux підписує його
початком `range`, а SQL — межею вікна. У Flux-файлі вгорі є закоментований простий варіант (лише `max`).

### 2.2 — tumbling проти sliding

```bash
./demo.sh sql 2_2_tumbling.sql    # вікна по 1 хв, що не перекриваються
./demo.sh sql 2_2_sliding.sql     # у кожній точці — середнє за попередні 3 хв
```

```
| window_start        | mean_1m | max_1m |      | time                          | raw   | sliding_3m |
| 2026-12-10T15:56:00 | 22.84   | 34.82  |      | 2026-12-10T16:02:34.690831586 | 21.37 | 23.36      |
| 2026-12-10T15:57:00 | 23.55   | 35.4   |      | 2026-12-10T16:02:32.681431129 | 34.96 | 23.36      |
| 2026-12-10T15:58:00 | 23.22   | 35.23  |      | 2026-12-10T16:02:32.681431128 | 25.27 | 23.24      |
```

Ковзне вікно в SQL — віконна функція `avg(...) OVER (ORDER BY time RANGE BETWEEN INTERVAL '3 minutes'
PRECEDING AND CURRENT ROW)`. Обидві криві рівні, ~23: стрибок 34.96 зсуває sliding лише на 0.1.
Стрибок записано з часом на 1 нс пізніше за звичайну точку — інакше він би її перезаписав (див. 1.1).

> **Бонус:** те саме на Flux (v2).

```bash
./demo.sh flux 2_2_tumbling.flux    # aggregateWindow(every: 1m) — period = every, вікна встик
./demo.sh flux 2_2_sliding.flux     # timedMovingAverage(every: 30s, period: 3m) — одне значення на 30 с
```

```
_time                 max_1m  mean_1m      |  _time (кінець вікна 3 хв)  _value
2026-12-10T15:56:00Z  34.89   23.12        |  2026-12-10T16:02:30Z       23.38
2026-12-10T15:57:00Z  35.40   23.55        |  2026-12-10T16:02:00Z       23.42
2026-12-10T15:58:00Z  35.23   23.22        |  2026-12-10T16:01:30Z       23.40
```

Tumbling у Flux — два потоки (`aggregateWindow` з `mean` і з `max`), склеєні `union` + `pivot`, як у 2.1.
Перша хвилина відрізняється від SQL (23.12 проти 22.84): Flux вирівнює `range` на хвилину
(`date.truncate`) і бере вікно повністю, SQL відрізає його по `now() - 6 хв`. Значення Flux не округлені.
Sliding у Flux дає одне значення на крок вікна (кожні 30 с), а `OVER (… RANGE …)` — у кожній точці;
мітка sliding у Flux — кінець вікна.

### 2.3 — аномалії

```bash
./demo.sh sql 2_3_anomalies.sql
```

```
| location | anomalies | max  | last_seen                     |
| room-A   | 46        | 36.0 | 2026-12-10T08:47:12.134416408 |
```

Поріг 32 °C за 30 хв перевищує тільки `room-A` — найпростіший детектор аномалій.

### 2.4 — по датчиках

```bash
./demo.sh sql 2_4_by_sensor.sql
```

```
| location | mean  | min   | max   | points |
| room-A   | 23.17 | 18.4  | 36.0  | 492    |
| room-B   | 18.91 | 14.09 | 23.7  | 447    |
| room-C   | 25.03 | 20.96 | 29.33 | 447    |
```

`GROUP BY location` — рядок на датчик. `room-C` найтепліша, але не аномальна; у `room-A` на 45 точок
більше — це стрибки.

<details>
<summary>Як у конспекті (Flux) — 2.2–2.4</summary>

Для 2.2 є готові бонусні скрипти: `v2/2_2_tumbling.flux`, `v2/2_2_sliding.flux` (див. 2.2).

```flux
// 2.2 tumbling і sliding
from(bucket: "metrics") |> range(start: -15m)
  |> filter(fn: (r) => r._measurement == "temperature" and r.location == "room-A" and r._field == "celsius")
  |> aggregateWindow(every: 1m, fn: mean, createEmpty: false)      // або: |> timedMovingAverage(every: 30s, period: 3m)

// 2.3 скільки разів кожен датчик перевищив поріг
from(bucket: "metrics") |> range(start: -30m)
  |> filter(fn: (r) => r._measurement == "temperature" and r._field == "celsius")
  |> filter(fn: (r) => r._value > 32.0)
  |> group(columns: ["location"])
  |> count()

// 2.4 одне середнє на датчик
from(bucket: "metrics") |> range(start: -15m)
  |> filter(fn: (r) => r._measurement == "temperature" and r._field == "celsius")
  |> group(columns: ["location"])
  |> mean()
```

</details>

---

## Частина 3. Grafana · v3 · SQL

```bash
./demo.sh grafana                                    # перевірка data source + дашборд «Temperature Monitoring»
```

```
data source «InfluxDB 3 (SQL)» (http://influxdb3:8181, SQL) → Save & Test: OK: OK
data source «InfluxDB 2 (Flux)» (http://influxdb2:8086, Flux) → Save & Test: OK: datasource is working. 3 buckets found
POST /api/dashboards/db → 200: success, url http://localhost:3000/d/temperature-monitoring/temperature-monitoring
./demo.sh gq 3_2_panel_temperature.sql               # запит панелі через Grafana, змінна = All
./demo.sh gq 3_2_panel_temperature.sql room-A        # змінна location = room-A
./demo.sh gq 3_3_panel_max_1m.sql                    # Stat: максимум за хвилину
./demo.sh gq 3_4_panel_anomalies.sql                 # Table аномалій
./demo.sh gq 3_2_panel_temperature.sql All now-15m 30000   # те саме з інтервалом 30 с
```

```
data source «InfluxDB 3 (SQL)» (http://influxdb3:8181, SQL) → Save & Test: OK: OK
data source «InfluxDB 2 (Flux)» (http://influxdb2:8086, Flux) → Save & Test: OK: datasource is working. 3 buckets found
POST /api/dashboards/db → 200: success, url http://localhost:3000/d/temperature-monitoring/temperature-monitoring

3_2_panel_temperature.sql  location=All
  виконано: SELECT date_bin(interval '2 second', time, …) AS time, location, avg(celsius) AS mean FROM temperature
            WHERE time >= '…' AND time <= '…' AND location IN ('room-A','room-B','room-C') GROUP BY 1, 2 ORDER BY 1
  location=room-A   точок  448  min  18.40  max  30.23  крок 2 с
3_3_panel_max_1m.sql  → room-A 35.34 | room-B 22.99 | room-C 28.70
3_4_panel_anomalies.sql  → 20 рядків: 08:47:12 room-A 34.03, 08:46:52 room-A 34.96, …
3_2 з інтервалом 30 с  → room-A min 22.23 max 25.65, крок 30 с
```

Data source описано у файлі `grafana/provisioning/datasources/influxdb.yml` — ті самі поля, що у формі
*Connections → Data sources → InfluxDB*: Query language `SQL`, URL `http://influxdb3:8181` (ім'я сервісу
в мережі Docker, не `localhost`), Database `metrics`, Token, Insecure Connection. Data source InfluxDB 2
(Flux) теж є — без панелей, для Explore. Дашборд: змінна `location` (All / кілька значень), панелі
Time series, Stat (поріг 32 → червоний) і Table аномалій, auto refresh 5s.

| Flux (конспект) | SQL | Що підставляє Grafana |
| --- | --- | --- |
| `range(start: v.timeRangeStart, stop: v.timeRangeStop)` | `WHERE $__timeFilter(time)` | `time >= '…' AND time <= '…'` |
| `aggregateWindow(every: v.windowPeriod, fn: mean)` | `$__dateBin(time)` + `GROUP BY` | `date_bin(interval '2 second', time, …)` |
| `r.location =~ /${location:regex}/` | `location IN (${location:singlequote})` | `'room-A','room-B','room-C'` |

**На графіку середніх пік 35 перетворюється на ~30, а з інтервалом 30 с — на ~26**: Grafana обирає
ширину вікна за шириною панелі й усереднює. У Stat і Table видно справжні 35.

---

## Частина 4. Downsampling: Task · v2 · Flux

```bash
./demo.sh bucket metrics-1m 90d          # bucket для агрегатів, retention 90 днів
./demo.sh task 4_1_task_mean.flux        # Task: щохвилини mean → metrics-1m
./demo.sh tasks                          # запуски (зачекайте ~1 хв)
./demo.sh flux 4_2_raw_room_a.flux       # сирі дані room-A за 5 хв
./demo.sh flux 4_2_agg_room_a.flux       # що в metrics-1m
./demo.sh task 4_3_task_mean_max.flux    # Task з mean і max (стара задача видаляється)
./demo.sh flux 4_2_agg_room_a.flux       # через 1–2 хв
```

```
Name        Retention   Shard group duration
metrics     infinite    168h0m0s
metrics-1m  2160h0m0s   24h0m0s

Status   ScheduledFor          StartedAt
success  2026-12-10T08:48:00Z  2026-12-10T08:48:10.011Z

stat     value                          ← сирі, 5 хв
points   164
max      35.86
mean     23.12

_time                 celsius_max  celsius_mean   ← metrics-1m
2026-12-10T08:48:00Z               23.14          ← лише mean (4_1)
2026-12-10T08:49:00Z  34.73        22.95          ← mean + max (4_3)
2026-12-10T08:50:00Z  35.40        23.33
```

Task — Flux-скрипт за розкладом: рядок `option task = {every: 1m, offset: 10s}` (в UI — поля форми).
`offset` відкладає запуск на 10 с, але `range(start: -1m)` рахується від запланованого часу, тож
агрегат стоїть рівно на межі хвилини. Шард-група безстрокового bucket — тиждень, 90-денного — доба.

**У хвилинному середньому пік 36 °C зник: лишилося 23.** Через рік, коли сирих даних не буде, інцидент
не знайти — тому `4_3` пише `max` поряд із `mean`: два потоки в одній задачі. Порядок важливий:
`aggregateWindow` → `group`; якщо `group()` поставити до агрегату, той відкидає `_measurement`, і `to()`
падає з `no column with label _measurement exists`.

У InfluxDB 3 Tasks і Flux немає: ті самі задачі розв'язують плагіни на Python (Processing Engine).

---

## Бонус. Скільки байтів займає точка · v2 і v3

> **Бонус.** Поглиблює тему стиснення. Можна пропустити: основна лінія лекції від цього не постраждає.

```bash
./demo.sh compress        # 3 набори × 300 000 точок в обидві бази, ~40 с
```

```
набір     InfluxDB 2 (TSM), Б  Б/точку  InfluxDB 3 (Parquet), Б  Б/точку
smooth                1040216     3.47                  2269712     7.57
noisy                 2080935     6.94                  4854376    16.18
constant                57053     0.19                  2037434     6.79
сира точка: 16 Б (8 час + 8 значення)
```

Ті самі значення й ті самі мітки часу в обох базах. TSM стискає час через delta-of-delta (рівний крок —
майже безкоштовно), значення — XOR із попереднім (Gorilla): константа важить 0.19 Б. **«Плавний датчик»
дав 16 / 3.47 ≈ 4.6×, а не 12:1** — кратність залежить від даних. Parquet (ZSTD) стискає гірше: колонка
часу коштує ~6.8 Б на рядок навіть для константи; виграш — стандартний формат (Spark, DuckDB, pandas) і
дешеве об'єктне сховище. Parquet-файли з'являються лише за потоку записів — скрипт сам «підштовхує» WAL.

---

## Прибирання

```bash
./demo.sh down    # зупинити контейнери й видалити томи
```

## Що забрати із заняття

1. Точка = серія (measurement + теги) + поле + час. Та сама серія з тим самим часом — перезапис;
   пачка рядків без часу отримує один час — в обох версіях.
2. В InfluxDB 2 (і Prometheus) кожна комбінація тегів — серія в індексі: унікальний ID у тезі множить
   серії, і старі серії після зміни схеми лишаються.
3. В InfluxDB 3 індексу серій немає: висока кардинальність не валить базу, але тип колонки фіксує
   перший запис, а тег чи поле визначає ключ точки.
4. Flux і SQL — ті самі кроки: `range` = `WHERE time`, `filter` = `WHERE`, `aggregateWindow` =
   `date_bin` + `GROUP BY`. Мітка вікна: `date_bin` — початок, `aggregateWindow` — кінець.
5. `mean` показує норму, `max` — проблему; Grafana додатково усереднює за шириною екрана.
6. Downsampling — задача, що читає минулий інтервал і пише агрегати в bucket з довшим retention;
   зберігайте `max` поряд із `mean`.
7. Стиснення залежить від даних і формату: TSM — частки байта для рівних даних, Parquet — більше, зате
   відкритий формат.

Найчастіша помилка — переносити правила однієї версії на іншу без перевірки: модель даних та сама,
а механіка зберігання й мова запитів — різні.
