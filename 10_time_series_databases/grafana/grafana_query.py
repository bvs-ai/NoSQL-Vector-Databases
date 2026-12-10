"""Бонус до частини 3. Виконати SQL-запит панелі ЧЕРЕЗ Grafana (POST /api/ds/query) — так, як його виконує панель.

Запуск: ./demo.sh gq <файл.sql у grafana/> [location] [from, типово now-15m] [інтервал, мс, типово 2000]
Grafana сама розкриває макроси $__timeFilter, $__dateBin, $__interval. Змінну дашборду ${location}
у браузері підставляє фронтенд — тут це робимо ми: значення з аргументу, або для All — усі значення,
які повертає запит змінної 3_1_variable_location.sql.
Друкує виконаний SQL (після підстановки макросів), скільки серій (фреймів) повернулося, для кожної —
location, кількість точок, min/max і крок між точками; для таблиці — перші рядки.
"""
import base64, json, os, sys, urllib.request, urllib.error
from datetime import datetime, timezone

GF = os.environ.get("GRAFANA_URL", "http://grafana:3000")
AUTH = "Basic " + base64.b64encode(b"admin:admin").decode()
HERE = os.path.dirname(__file__)
name = sys.argv[1]
loc = sys.argv[2] if len(sys.argv) > 2 else "All"
frm = sys.argv[3] if len(sys.argv) > 3 else "now-15m"
interval = int(sys.argv[4]) if len(sys.argv) > 4 else 2000


def load(file):
    meta, sql = {"format": "time_series", "datasource": "influxdb3-sql"}, []
    for line in open(os.path.join(HERE, file)):
        if line.startswith("--"):
            k, _, v = line[2:].partition(":")
            if k.strip() in meta and v.strip():
                meta[k.strip()] = v.strip()
        elif line.strip():
            sql.append(line.rstrip())
    return "\n".join(sql), meta


def ds_query(sql, meta):
    body = {"from": frm, "to": "now", "queries": [{
        "refId": "A", "datasource": {"type": "influxdb", "uid": meta["datasource"]},
        "rawSql": sql, "rawQuery": True, "editorMode": "code", "format": meta["format"],
        "intervalMs": interval, "maxDataPoints": 500}]}
    req = urllib.request.Request(GF + "/api/ds/query", data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": AUTH, "Content-Type": "application/json"})
    try:
        res = json.loads(urllib.request.urlopen(req).read())["results"]["A"]
    except urllib.error.HTTPError as e:
        res = json.loads(e.read())["results"]["A"]
    if "error" in res:
        sys.exit("Помилка: " + res["error"])
    return res.get("frames", [])


sql, meta = load(name)
if "${location" in sql:
    if loc == "All":
        vals = ds_query(*load("3_1_variable_location.sql"))[0]["data"]["values"][0]
    else:
        vals = loc.split(",")
    sql = sql.replace("${location:singlequote}", ",".join(f"'{v}'" for v in vals)).replace("${location}", vals[0])

frames = ds_query(sql, meta)
print(f"{name}  location={loc}  діапазон {frm}..now  формат {meta['format']}  → фреймів: {len(frames)}")
ex = frames[0]["schema"].get("meta", {}).get("executedQueryString") if frames else None
if ex:
    print("  виконано:", " ".join(ex.split()))


def fmt(v, typ):
    if typ == "time" and isinstance(v, (int, float)):
        return datetime.fromtimestamp(v / 1000, timezone.utc).strftime("%H:%M:%S")
    return f"{v:.2f}" if isinstance(v, float) else str(v)


for fr in frames:
    fields, vals = fr["schema"]["fields"], fr["data"]["values"]
    n = len(vals[0]) if vals else 0
    if meta["format"] == "table":
        print("  " + " | ".join(f["name"] for f in fields) + f"   (рядків: {n})")
        for i in range(min(n, 6)):
            print("  " + " | ".join(fmt(vals[c][i], fields[c].get("type")) for c in range(len(fields))))
        continue
    tcol = next((i for i, f in enumerate(fields) if f.get("type") == "time"), None)
    for c, f in enumerate(fields):
        if f.get("type") != "number":
            continue
        who = ",".join(f"{k}={v}" for k, v in (f.get("labels") or {}).items()) or f["name"]
        v = [x for x in vals[c] if x is not None]
        line = f"  {who:<17} точок {len(v):>4}"
        if v:
            line += f"  min {min(v):6.2f}  max {max(v):6.2f}"
        if tcol is not None and len(v) > 1:
            ts = [t for t, x in zip(vals[tcol], vals[c]) if x is not None]
            line += f"  крок {min(b - a for a, b in zip(ts, ts[1:])) / 1000:g} с"
        print(line)
