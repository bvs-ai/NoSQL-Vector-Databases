#!/usr/bin/env bash
# Допоміжний скрипт: кожна команда — це одна звичайна команда docker.
# Перед виконанням скрипт друкує її (рядок з $), щоб було видно, що саме запускається.

cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1   # для Git Bash на Windows: не перетворювати шляхи /scripts/...

SENTINEL=(-f docker-compose-sentinel.yml)
# -it — тільки коли є термінал (щоб працював Ctrl+C); у файл/пайп — без -t.
if [ -t 0 ] && [ -t 1 ]; then TTY=-it; else TTY=-i; fi

# Друкує команду (як її можна набрати руками) і виконує її.
run() {
  local line="" a
  for a in "$@"; do
    case "$a" in
      *[!A-Za-z0-9_./:=-]*) line+=" '$a'" ;;   # є пробіли чи спецсимволи — беремо в лапки
      *)                    line+=" $a" ;;
    esac
  done
  echo "\$$line"
  "$@"
}

cmd="$1"; shift
case "$cmd" in
  # --- частини 1–3: один Redis ---
  up)        run docker compose up -d --wait
             run docker compose ps ;;
  cli)       run docker exec $TTY app-redis redis-cli "$@" ;;
  py)        run docker exec $TTY redis-py python "/scripts/$1" ;;
  cli-file)  # файл команд redis-cli: кожна команда — як в інтерактивному redis-cli; "#! sleep N" — пауза
             echo "\$ docker exec -i app-redis redis-cli --no-raw  # команди з scripts/$1, по одній"
             while IFS= read -r line || [ -n "$line" ]; do
               case "$line" in
                 '#! sleep '*) echo "   … чекаємо ${line#'#! sleep '} с"; sleep "${line#'#! sleep '}" ;;
                 '#'*)         echo "$line" ;;
                 '')           ;;
                 *)            echo "127.0.0.1:6379> $line"
                               printf '%s\n' "$line" | docker exec -i app-redis redis-cli --no-raw ;;
               esac
             done < "scripts/$1" ;;
  step)      # крок за номером: ./demo.sh step 2.1 → scripts/2_1_*.py або *.redis (кроки 4.x — у контейнері sentinel-py)
             f=$(cd scripts && ls "${1/./_}"_*.* 2>/dev/null)
             case "$f" in
               *.redis) "$0" cli-file "$f" ;;
               4_*.py)  "$0" s-py "$f" ;;
               ?*)      "$0" py "$f" ;;
               *)       echo "Немає кроку '$1'. Є: $(cd scripts && ls [0-9]_*.* | sed -E 's/^([0-9]+)_([0-9]+)_.*/\1.\2/' | xargs)"
                        exit 1 ;;
             esac ;;
  down)      run docker compose down -v ;;

  # --- частина 4: master + 2 репліки + 3 Sentinel ---
  s-up)      run docker compose "${SENTINEL[@]}" up -d --wait
             run docker compose "${SENTINEL[@]}" ps --format 'table {{.Name}}\t{{.Status}}' ;;
  s-status)  run docker exec sentinel-1 redis-cli -p 26379 INFO sentinel
             run docker exec sentinel-1 redis-cli -p 26379 SENTINEL get-master-addr-by-name mymaster ;;
  s-roles)   for c in redis-master redis-replica-1 redis-replica-2; do
               if [ "$(docker inspect -f '{{.State.Running}}' $c 2>/dev/null)" = true ]; then
                 ip=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' $c)
                 role=$(docker exec $c redis-cli INFO replication | grep '^role:' | tr -d '\r')
                 echo "$c  $ip  $role"
               else
                 echo "$c  —  зупинений"
               fi
             done ;;
  s-logs)    run docker logs -f sentinel-1 ;;
  s-py)      run docker exec $TTY sentinel-py python "/scripts/${1:-4_1_sentinel_client.py}" ;;
  s-down)    run docker compose "${SENTINEL[@]}" down -v ;;
  *)
    echo "Частини 1–3 (один Redis, контейнер app-redis):"
    echo "  ./demo.sh up                запустити Redis і контейнер з Python"
    echo "  ./demo.sh cli [команда]     redis-cli: інтерактивно або одна команда (./demo.sh cli PING)"
    echo "  ./demo.sh py <файл.py>      запустити скрипт із scripts/ у контейнері redis-py"
    echo "  ./demo.sh cli-file <f.redis> виконати файл команд redis-cli (./demo.sh cli-file 1_1_strings.redis)"
    echo "  ./demo.sh step <N.M>        запустити крок за номером (./demo.sh step 2.1 → 2_1_leaderboard.py)"
    echo "  ./demo.sh down              зупинити й видалити дані"
    echo "Частина 4 (Sentinel):"
    echo "  ./demo.sh s-up              master + 2 репліки + 3 Sentinel + контейнер з Python"
    echo "  ./demo.sh s-status          стан з погляду Sentinel і поточна адреса master"
    echo "  ./demo.sh s-roles           IP і роль кожного вузла Redis"
    echo "  ./demo.sh s-logs            журнал sentinel-1 (Ctrl+C — вийти)"
    echo "  ./demo.sh s-py [файл.py]    клієнт через Sentinel (типово 4_1_sentinel_client.py)"
    echo "  ./demo.sh s-down            зупинити й видалити топологію Sentinel"
    ;;
esac
