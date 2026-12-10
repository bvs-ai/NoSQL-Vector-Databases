"""Бонус. Скільки байтів на диску займає одна точка: InfluxDB 2 (TSM, Gorilla) проти InfluxDB 3 (Parquet).

Запуск: ./demo.sh compress [N]      (типово N = 300 000 точок на набір, ~1 хв)
Що робить: генерує три набори по N точок і пише ОДНІ Й ТІ САМІ рядки (ті самі значення й мітки часу)
в обидві бази:
  smooth   — «температура» з кроком 0.1 °C, що повільно блукає (як справжній датчик);
  noisy    — випадкові float64 без округлення (найгірший випадок для XOR-стиснення);
  constant — одне й те саме значення (найкращий випадок).
Усі N точок — рівномірно всередині ОДНІЄЇ закритої хвилини: так в InfluxDB 3 кожен набір — один
Parquet-файл (Core ріже файли за gen1-duration = 1 хв і не має компакції).
InfluxDB 2: bucket compress-<набір>; рахуємо .tsm-файли (кеш скидається на диск після 10 с тиші).
InfluxDB 3: БД compress, таблиця <набір>; рахуємо system.parquet_files.
Сира точка = 8 байтів час + 8 байтів float64 = 16 байтів.
"""
import glob, json, os, random, sys, time, urllib.request

V2, T2 = os.environ.get("INFLUX2_URL", "http://localhost:8086"), "Token " + os.environ.get("INFLUX2_TOKEN", "mytoken-change-me-in-production")
V3, T3 = os.environ.get("INFLUX3_URL", "http://localhost:8181"), "Bearer " + os.environ.get("INFLUX3_TOKEN", "apiv3_mytoken-change-me-in-production")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 300_000
KINDS = ("smooth", "noisy", "constant")


def http(method, url, auth, body=None, ctype="text/plain"):
    req = urllib.request.Request(url, data=body, method=method, headers={"Authorization": auth, "Content-Type": ctype})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    return json.loads(data) if data.strip().startswith((b"{", b"[")) else None


def sql(q):
    return http("POST", V3 + "/api/v3/query_sql", T3, json.dumps({"db": "compress", "q": q, "format": "json"}).encode(),
                "application/json")


org_id = http("GET", V2 + "/api/v2/orgs?org=myorg", T2)["orgs"][0]["id"]
minute = (time.time_ns() // 60_000_000_000 - 2) * 60_000_000_000      # закрита хвилина 2 хв тому
step = 60_000_000_000 // N
bucket_id = {}
for kind in KINDS:
    for b in http("GET", f"{V2}/api/v2/buckets?name=compress-{kind}", T2)["buckets"]:
        http("DELETE", f"{V2}/api/v2/buckets/{b['id']}", T2)
    bucket_id[kind] = http("POST", V2 + "/api/v2/buckets", T2, json.dumps(
        {"orgID": org_id, "name": f"compress-{kind}", "retentionRules": []}).encode(), "application/json")["id"]
    v, lines = 22.0, []
    for i in range(N):
        if kind == "smooth":
            v = round(v + random.choice((-0.1, 0.0, 0.0, 0.1)), 1); val = v
        elif kind == "noisy":
            val = random.uniform(15, 30)
        else:
            val = 22.0
        lines.append(f"{kind},location=room-A celsius={val!r} {minute + i * step}")
        if len(lines) == 20_000 or i == N - 1:
            body = "\n".join(lines).encode()
            http("POST", f"{V2}/api/v2/write?org=myorg&bucket=compress-{kind}&precision=ns", T2, body)
            http("POST", f"{V3}/api/v3/write_lp?db=compress&no_sync=true", T3, body)
            lines = []
    print(f"{kind:<9} записано {N} точок в InfluxDB 2 і InfluxDB 3", flush=True)


def tsm(kind):
    files = glob.glob(f"/influx2/engine/data/{bucket_id[kind]}/autogen/*/*.tsm")
    return sum(os.path.getsize(f) for f in files)


print("чекаємо: InfluxDB 2 — кеш → TSM, InfluxDB 3 — WAL → Parquet…", flush=True)
for _ in range(120):     # InfluxDB 3 робить знімок WAL → Parquet кожні 10 WAL-файлів: «підштовхуємо» записами
    http("POST", V3 + "/api/v3/write_lp?db=compress", T3, b"tick v=1")
    time.sleep(1)
    rows = sql("SELECT table_name, sum(row_count) AS r FROM system.parquet_files GROUP BY 1")
    if sum(x["r"] for x in rows if x["table_name"] in KINDS) >= 3 * N and all(tsm(k) for k in KINDS):
        time.sleep(5)
        break

pq = {x["table_name"]: x["b"] for x in sql("SELECT table_name, sum(size_bytes) AS b FROM system.parquet_files GROUP BY 1")}
print(f"\n{'набір':<9} {'InfluxDB 2 (TSM), Б':>20} {'Б/точку':>8} {'InfluxDB 3 (Parquet), Б':>24} {'Б/точку':>8}")
for kind in KINDS:
    b2, b3 = tsm(kind), pq.get(kind, 0)
    print(f"{kind:<9} {b2:>20} {b2 / N:>8.2f} {b3:>24} {b3 / N:>8.2f}")
print("сира точка: 16 Б (8 час + 8 значення)")
