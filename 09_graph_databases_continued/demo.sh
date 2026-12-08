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
  up)      run docker compose up -d --wait
           run docker compose ps --format 'table {{.Name}}\t{{.Status}}\t{{.Ports}}' ;;
  cy)      run "${CS[@]}" --format verbose -f "/scripts/$1" ;;
  step)    # крок за номером: ./demo.sh step 2.3 → scripts/2_3_*.cypher
           # Кроки з кількох файлів або з reset — так, як у рядку «Запуск:» на початку файлу.
           case "$1" in
             3.0) "$0" reset && "$0" cy 3_0_dataset.cypher ;;
             3.5) "$0" sys 3_5_trigger_install.cypher || exit 1
                  echo "# чекаємо 3 с: APOC перечитує тригери раз на apoc.trigger.refresh = 2000 мс"
                  sleep 3
                  "$0" cy 3_5_trigger_check.cypher ;;
             3.6) "$0" reset || exit 1
                  "$0" cy 3_6_trigger_small_node.cypher   # очікувана помилка в останньому запиті
                  "$0" cy 3_6_check.cypher ;;
             *)   f=$(cd scripts && ls "${1/./_}"_*.cypher 2>/dev/null)
                  if [[ "$1" == [0-9]*.[0-9]* && -n "$f" ]]; then
                    "$0" cy "$f"
                  else
                    echo "Немає кроку '$1'. Є: $(cd scripts && ls [1-9]_[0-9]_*.cypher | sed -E 's/^([0-9]+)_([0-9]+)_.*/\1.\2/' | uniq | xargs)"
                    exit 1
                  fi ;;
           esac ;;
  q)       run "${CS[@]}" --format verbose "$*" ;;
  sys)     run "${CS[@]}" -d system --format verbose -f "/scripts/$1" ;;
  sh)      run docker exec $TTY neo4j cypher-shell -u neo4j -p secret12345 ;;
  reset)   run "${CS[@]}" -d system "CALL apoc.trigger.dropAll('neo4j') YIELD name RETURN count(name) AS triggers_dropped"
           run "${CS[@]}" -f /scripts/0_reset.cypher ;;
  plugins) run "${CS[@]}" --format plain "RETURN apoc.version() AS apoc, gds.version() AS gds" ;;
  logs)    run docker compose logs -f neo4j ;;
  down)    run docker compose down -v ;;
  *)
    echo "  ./demo.sh up                 запустити Neo4j з APOC і GDS (перший раз ~1 хв: плагіни качаються з інтернету)"
    echo "  ./demo.sh plugins            версії APOC і GDS (перевірка, що плагіни підключились)"
    echo "  ./demo.sh step <N.M>         виконати крок за номером (./demo.sh step 4.1 → 4_1_pagerank.cypher)"
    echo "  ./demo.sh cy <файл.cypher>   виконати файл зі scripts/ у cypher-shell"
    echo "  ./demo.sh q '<запит>'        виконати один запит Cypher"
    echo "  ./demo.sh sys <файл.cypher>  виконати файл у базі system (керування тригерами в APOC 5)"
    echo "  ./demo.sh sh                 інтерактивний cypher-shell (вихід — :exit)"
    echo "  ./demo.sh reset              видалити всі вузли, зв'язки, індекси, тригери й проекції GDS"
    echo "  ./demo.sh logs               лог Neo4j"
    echo "  ./demo.sh down               зупинити й видалити дані"
    echo "Neo4j Browser: http://localhost:7474  (neo4j / secret12345)" ;;
esac
