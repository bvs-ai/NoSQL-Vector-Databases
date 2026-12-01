#!/usr/bin/env bash
# Допоміжний скрипт: кожна команда — це одна звичайна команда docker.
# Перед виконанням скрипт друкує її (рядок з $), щоб було видно, що саме запускається.

cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1   # для Git Bash на Windows: не перетворювати шляхи /scripts/...

if [ -t 0 ] && [ -t 1 ]; then TTY=-it; else TTY=-i; fi

run() {
  local line="" a
  for a in "$@"; do
    case "$a" in
      *[!A-Za-z0-9_./:=-]*) line+=" '$a'" ;;
      *)                    line+=" $a" ;;
    esac
  done
  echo "\$$line"
  "$@"
}

cmd="$1"; shift
case "$cmd" in
  up)     run docker compose up -d --wait
          run docker compose ps --format 'table {{.Name}}\t{{.Status}}\t{{.Ports}}' ;;
  py)     run docker exec $TTY ann-py /venv/bin/python "/scripts/$1" "${@:2}" ;;
  step)   # крок за номером: ./demo.sh step 1.2 → scripts/1_2_*.py (решта аргументів — скрипту)
          f=$(cd scripts && ls "${1/./_}"_*.py 2>/dev/null)
          if [[ "$1" == [0-9]*.[0-9]* && -n "$f" ]]; then
            "$0" py "$f" "${@:2}"
          else
            echo "Немає кроку '$1'. Є: $(cd scripts && ls [0-9]_*.py | sed -E 's/^([0-9]+)_([0-9]+)_.*/\1.\2/' | xargs)"
            exit 1
          fi ;;
  sh)     run docker exec $TTY ann-py bash ;;
  logs)   run docker compose logs -f py ;;
  down)   run docker compose down -v ;;
  *)
    echo "  ./demo.sh up              Qdrant + контейнер з Python (перший раз — 3–5 хв на встановлення)"
    echo "  ./demo.sh step <N.M>      запустити крок за номером (./demo.sh step 1.2 → 1_2_hnsw.py)"
    echo "  ./demo.sh py <файл.py>    запустити скрипт із scripts/ у контейнері ann-py"
    echo "  ./demo.sh sh              shell у контейнері з Python"
    echo "  ./demo.sh logs            лог встановлення залежностей"
    echo "  ./demo.sh down            зупинити й видалити дані (Qdrant, venv, кеш моделі)"
    echo "Dashboard Qdrant: http://localhost:6333/dashboard" ;;
esac
