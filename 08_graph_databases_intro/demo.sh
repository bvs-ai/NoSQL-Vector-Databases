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

CS=(docker exec -i neo4j cypher-shell -u neo4j -p secret12345)

cmd="$1"; shift
case "$cmd" in
  up)     run docker compose up -d --wait
          run docker compose ps --format 'table {{.Name}}\t{{.Status}}\t{{.Ports}}' ;;
  cy)     run "${CS[@]}" --format verbose -f "/scripts/$1" ;;
  step)   # крок за номером: ./demo.sh step 1.2 → scripts/1_2_*.cypher
          f=$(cd scripts && ls "${1/./_}"_*.cypher 2>/dev/null)
          if [[ "$1" == [0-9]*.[0-9]* && -n "$f" ]]; then
            "$0" cy "$f"
          else
            echo "Немає кроку '$1'. Є: $(cd scripts && ls [0-9]_[0-9]_*.cypher | sed -E 's/^([0-9]+)_([0-9]+)_.*/\1.\2/' | xargs)"
            exit 1
          fi ;;
  q)      run "${CS[@]}" --format verbose "$*" ;;
  sh)     run docker exec $TTY neo4j cypher-shell -u neo4j -p secret12345 ;;
  reset)  run "${CS[@]}" -f /scripts/0_reset.cypher ;;
  logs)   run docker compose logs -f neo4j ;;
  down)   run docker compose down -v ;;
  *)
    echo "  ./demo.sh up                 запустити Neo4j (перший раз ~30 с)"
    echo "  ./demo.sh step <N.M>         виконати крок за номером (./demo.sh step 1.2 → 1_2_merge.cypher)"
    echo "  ./demo.sh cy <файл.cypher>   виконати файл зі scripts/ у cypher-shell"
    echo "  ./demo.sh q '<запит>'        виконати один запит Cypher"
    echo "  ./demo.sh sh                 інтерактивний cypher-shell (вихід — :exit)"
    echo "  ./demo.sh reset              видалити всі вузли, зв'язки, індекси й обмеження"
    echo "  ./demo.sh logs               лог Neo4j"
    echo "  ./demo.sh down               зупинити й видалити дані"
    echo "Neo4j Browser: http://localhost:7474  (neo4j / secret12345)" ;;
esac
