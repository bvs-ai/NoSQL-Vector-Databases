#!/usr/bin/env bash
# Допоміжний скрипт: кожна команда — це одна звичайна команда docker (або curl).
# Перед виконанням скрипт друкує її (рядок з $), щоб було видно, що саме запускається.

cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1   # для Git Bash на Windows: не перетворювати шляхи /scripts/...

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
  up)       run docker compose up -d --wait
            run docker compose ps --format 'table {{.Name}}\t{{.Status}}\t{{.Ports}}' ;;
  py)       run docker exec $TTY vector-py /venv/bin/python "/scripts/$1" "${@:2}" ;;
  sh-file)  # файл shell-команд (curl до REST API Qdrant): друкує кожну команду і її відповідь
            while IFS= read -r line || [ -n "$line" ]; do
              case "$line" in
                '#'*) echo "$line" ;;
                '')   ;;
                *)    echo "\$ $line"; bash -c "$line"; echo ;;
              esac
            done < "scripts/$1" ;;
  step)     # крок за номером: ./demo.sh step 2.1 → scripts/2_1_*.py або *.sh
            f=$(cd scripts && ls "${1/./_}"_*.* 2>/dev/null)
            case "$f" in
              *.sh) "$0" sh-file "$f" ;;
              ?*)   "$0" py "$f" ;;
              *)    echo "Немає кроку '$1'. Є: $(cd scripts && ls [0-9]_*.* | sed -E 's/^([0-9]+)_([0-9]+)_.*/\1.\2/' | xargs)"
                    exit 1 ;;
            esac ;;
  sh)       run docker exec $TTY vector-py bash ;;
  logs)     run docker compose logs -f py ;;
  down)     # дані Chroma лежать у scripts/ і належать root із контейнера — видаляємо з контейнера
            run docker exec vector-py rm -rf /scripts/my_vectordb /scripts/articles_db
            run docker compose down -v ;;
  *)
    echo "  ./demo.sh up              Qdrant + контейнер з Python (перший раз — 2–4 хв на встановлення)"
    echo "  ./demo.sh step <N.M>      запустити крок за номером (./demo.sh step 2.1 → 2_1_chroma_intro.py)"
    echo "  ./demo.sh py <файл.py>    запустити скрипт із scripts/ у контейнері vector-py"
    echo "  ./demo.sh sh-file <f.sh>  виконати файл команд curl (./demo.sh sh-file 3_2_collection_info.sh)"
    echo "  ./demo.sh sh              shell у контейнері з Python"
    echo "  ./demo.sh logs            лог встановлення залежностей"
    echo "  ./demo.sh down            зупинити й видалити дані (Chroma, Qdrant, venv, кеш моделі)"
    echo "Dashboard Qdrant: http://localhost:6333/dashboard" ;;
esac
