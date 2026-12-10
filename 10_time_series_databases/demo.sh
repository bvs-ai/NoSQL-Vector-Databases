#!/usr/bin/env bash
# Пульт демо: кожна команда — одна-дві звичайні команди docker.
# Перед виконанням скрипт друкує її (рядок з $), щоб було видно, що саме запускається
# і в яку базу: mix-influxdb2 — InfluxDB 2 (Flux), mix-influxdb3 — InfluxDB 3 (SQL).

cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1   # для Git Bash на Windows: не перетворювати шляхи /scripts/...

run() {
  local line="" a
  for a in "$@"; do
    case "$a" in
      *[!A-Za-z0-9_./:=@,-]*) line+=" '$a'" ;;
      *)                      line+=" $a" ;;
    esac
  done
  echo "\$$line"
  "$@"
}

V2=(docker exec mix-influxdb2 influx)        # CLI InfluxDB 2: influx (токен уже в конфігу контейнера)
V3=(docker exec mix-influxdb3 influxdb3)     # CLI InfluxDB 3: influxdb3 (токен — зі змінної середовища)
PY=(docker compose --progress quiet --profile client run --rm --no-deps sensor python -u)   # Python у клієнтському контейнері

lp2() { run "${V2[@]}" write -b metrics -f "/scripts/$1" && echo "v2: OK, записано $(grep -c . "scripts/$1") рядків"; }
lp3() { run "${V3[@]}" write -d metrics -f "/scripts/$1"; }

cmd="$1"; shift
case "$cmd" in
  up)          run docker compose up -d --wait influxdb2 influxdb3 grafana
               run docker compose ps --format 'table {{.Name}}\t{{.Status}}\t{{.Ports}}' ;;
  status)      run docker compose --profile client ps --format 'table {{.Name}}\t{{.Status}}'
               run docker stats --no-stream --format 'table {{.Name}}\t{{.MemUsage}}' \
                   mix-influxdb2 mix-influxdb3 mix-grafana $(docker ps -q -f name=mix-sensor) ;;
  lp)          case "${2:-both}" in               # Line Protocol: типово в обидві бази
                 v2)   lp2 "$1" ;;
                 v3)   lp3 "$1" ;;
                 *)    lp2 "$1"; lp3 "$1" ;;
               esac ;;
  flux)        run "${V2[@]}" query -f "/scripts/v2/$1" ;;                 # Flux → InfluxDB 2
  sql)         run "${V3[@]}" query -d "${2:-metrics}" -f "/scripts/v3/$1" ;;   # SQL → InfluxDB 3
  py)          f="$1"; shift; run "${PY[@]}" "/scripts/$f" "$@" ;;
  sensor)      run docker compose --profile client up -d sensor ;;
  sensor-logs) run docker compose --profile client logs --tail "${1:-12}" sensor ;;
  sensor-stop) run docker compose --profile client stop sensor ;;
  bucket)      run "${V2[@]}" bucket create -n "${1:-metrics-1m}" -r "${2:-90d}"
               run "${V2[@]}" bucket list ;;
  task)        # створити Task з файлу scripts/v2/; попередні задачі спершу видаляються
               for id in $("${V2[@]}" task list --hide-headers | awk '{print $1}'); do
                 run "${V2[@]}" task delete -i "$id" >/dev/null
               done
               run "${V2[@]}" task create -f "/scripts/v2/$1" ;;
  tasks)       for id in $("${V2[@]}" task list --hide-headers | awk '{print $1}'); do
                 run "${V2[@]}" task run list --task-id "$id" --limit "${1:-3}"
               done ;;
  grafana)     run "${PY[@]}" /grafana/grafana_setup.py ;;
  gq)          run "${PY[@]}" /grafana/grafana_query.py "$@" ;;
  compress)    run "${PY[@]}" /scripts/b_compression.py "$@" ;;
  down)        run docker compose --profile client down -v ;;
  *)
    echo "Стенд:"
    echo "  ./demo.sh up                     запустити InfluxDB 2, InfluxDB 3 і Grafana"
    echo "  ./demo.sh status                 контейнери й пам'ять"
    echo "  ./demo.sh sensor                 симулятор датчиків у фоні: пише в обидві бази"
    echo "  ./demo.sh sensor-logs [N]        останні N рядків логу симулятора"
    echo "  ./demo.sh sensor-stop            зупинити симулятор"
    echo "  ./demo.sh down                   зупинити все й видалити дані"
    echo "Обидві бази:"
    echo "  ./demo.sh lp <файл.lp> [v2|v3]   записати Line Protocol зі scripts/ (типово — в обидві)"
    echo "  ./demo.sh compress [N]           бонус: байтів на точку в InfluxDB 2 і InfluxDB 3"
    echo "InfluxDB 2 · Flux:"
    echo "  ./demo.sh flux <файл.flux>       виконати Flux-запит зі scripts/v2/"
    echo "  ./demo.sh bucket [ім'я] [строк]  створити bucket (типово metrics-1m на 90d)"
    echo "  ./demo.sh task <файл.flux>       створити Task зі scripts/v2/ (старі задачі видаляються)"
    echo "  ./demo.sh tasks [N]              останні N запусків задачі"
    echo "InfluxDB 3 · SQL:"
    echo "  ./demo.sh sql <файл.sql> [db]    виконати SQL-запит зі scripts/v3/ (типово БД metrics)"
    echo "  ./demo.sh py <скрипт.py> [арг]   Python-скрипт зі scripts/ у клієнтському контейнері"
    echo "  ./demo.sh grafana                дашборд у Grafana (SQL, InfluxDB 3) через HTTP API"
    echo "  ./demo.sh gq <файл.sql> [loc]    виконати запит панелі ЧЕРЕЗ Grafana (grafana/…) — бонус"
    echo "InfluxDB 2: http://localhost:8086 (admin / adminpassword)   InfluxDB 3: http://localhost:8181 (лише API)"
    echo "Grafana: http://localhost:3000 (admin / admin)" ;;
esac
