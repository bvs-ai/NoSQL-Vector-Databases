"""Частина 3 через HTTP API Grafana — те саме, що можна зробити мишкою в UI (див. README).

Запуск: ./demo.sh grafana   (у клієнтському контейнері, у мережі Docker)
Що робить:
1) перевіряє обидва data source — як кнопка Save & Test. Їх Grafana створила сама під час старту
   з файлу grafana/provisioning/datasources/influxdb.yml: «InfluxDB 3 (SQL)» і «InfluxDB 2 (Flux)»;
2) створює дашборд «Temperature Monitoring» на InfluxDB 3 (SQL): змінна location (All / кілька значень),
   три панелі — Time series температури, Stat «максимум за хвилину» (поріг 32 → червоний), Table аномалій;
   auto refresh 5s. Запити панелей — з файлів grafana/3_*.sql (рядки-коментарі «--» не надсилаються).
"""
import base64, json, os, urllib.request, urllib.error

GF = os.environ.get("GRAFANA_URL", "http://grafana:3000")
AUTH = "Basic " + base64.b64encode(b"admin:admin").decode()
HERE = os.path.dirname(__file__)
DS = {"type": "influxdb", "uid": "influxdb3-sql"}


def api(method, path, body=None):
    req = urllib.request.Request(GF + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": AUTH, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def load(name):
    """SQL без рядків-коментарів + формат із заголовка «-- format: …»."""
    fmt, sql = "time_series", []
    for line in open(os.path.join(HERE, name)):
        if line.startswith("-- format:"):
            fmt = line.split(":", 1)[1].strip()
        elif line.strip() and not line.startswith("--"):
            sql.append(line.rstrip())
    return "\n".join(sql), fmt


# 1. Connections → Data sources: обидва вже є (provisioning) — натискаємо Save & Test
for uid in ("influxdb3-sql", "influxdb2-flux"):
    st, d = api("GET", f"/api/datasources/uid/{uid}")
    st, r = api("GET", f"/api/datasources/uid/{uid}/health")
    print(f"data source «{d.get('name')}» ({d.get('url')}, {d.get('jsonData', {}).get('version')}) "
          f"→ Save & Test: {r.get('status')}: {r.get('message')}")


# 2. Dashboards → New dashboard
def panel(pid, kind, title, file, grid, **extra):
    sql, fmt = load(file)
    return {"id": pid, "type": kind, "title": title, "gridPos": grid, "datasource": DS,
            "targets": [{"refId": "A", "datasource": DS, "rawSql": sql, "rawQuery": True,
                         "editorMode": "code", "format": fmt}], **extra}


celsius = {"defaults": {"unit": "celsius"}, "overrides": []}
red32 = {"defaults": {"unit": "celsius", "thresholds": {"mode": "absolute", "steps": [
    {"color": "green", "value": None}, {"color": "red", "value": 32}]}}, "overrides": []}
dashboard = {
    "uid": "temperature-monitoring", "title": "Temperature Monitoring",
    "refresh": "5s", "time": {"from": "now-15m", "to": "now"},
    "templating": {"list": [{
        "name": "location", "type": "query", "datasource": DS,
        "query": load("3_1_variable_location.sql")[0], "refresh": 2,    # 2 = оновлювати при зміні діапазону
        "includeAll": True, "multi": True, "current": {"text": "All", "value": "$__all"},
    }]},
    "panels": [
        panel(1, "timeseries", "Температура ($location)", "3_2_panel_temperature.sql",
              {"x": 0, "y": 0, "w": 16, "h": 9}, fieldConfig=celsius),
        panel(2, "stat", "Максимум за останню хвилину", "3_3_panel_max_1m.sql",
              {"x": 16, "y": 0, "w": 8, "h": 9}, fieldConfig=red32,
              # формат Table → кожен рядок (датчик) окремим значенням; інакше Stat бере ОСТАННІЙ рядок
              options={"reduceOptions": {"values": True, "calcs": [], "fields": ""},
                       "textMode": "value_and_name", "colorMode": "background", "graphMode": "none"}),
        panel(3, "table", "Аномалії (> 32°C)", "3_4_panel_anomalies.sql", {"x": 0, "y": 9, "w": 24, "h": 8}),
    ],
}
st, r = api("POST", "/api/dashboards/db", {"dashboard": dashboard, "overwrite": True})
print(f"POST /api/dashboards/db → {st}: {r.get('status')}, url http://localhost:3000{r.get('url', '')}")
