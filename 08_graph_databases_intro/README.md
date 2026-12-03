# Лекція 8. Практика: вступ до графових баз даних (Neo4j)

Чотири частини: модель даних (`CREATE` проти `MERGE`, вузол чи властивість),
мова Cypher (`MATCH`, `OPTIONAL MATCH`, `WITH`), обхід графа (шляхи змінної довжини,
`shortestPath`) і продуктивність (індекси, `EXPLAIN`, `PROFILE`).

Середовище — один контейнер Neo4j 5.18 Community. Мережа й ключі не потрібні, вивід
детермінований, крім `elementId`, часу виконання і порядку рядків там, де немає `ORDER BY`
(див. `2_3`, `3_4`). Запити можна
виконувати двома способами:

- **у Neo4j Browser** — `http://localhost:7474`, логін `neo4j`, пароль `secret12345`. Так іде
  заняття: Browser малює граф і показує план запиту картинкою;
- **з терміналу** — `./demo.sh cy <файл>` виконує файл зі `scripts/` у `cypher-shell`. Так
  отримано всі виводи нижче. Той самий запит можна скопіювати з файлу в Browser.

Кожна команда `./demo.sh` — це одна звичайна команда `docker`: скрипт спершу друкує її (рядок з
`$`), а потім виконує. На Windows запускайте з WSL або Git Bash.

| Файл | Що показує | Статус |
| --- | --- | --- |
| `1_1_create_duplicates.cypher` | `CREATE` тричі — три Аліси | основне |
| `1_2_merge.cypher` | `MERGE` тричі — одна Аліса | основне |
| `1_3_event_log.cypher` | подія як вузол проти зв'язку з лічильником | основне |
| `2_0_dataset.cypher` | навчальний граф: 6 людей, 4 фільми | основне |
| `2_1_match_inner_join.cypher` | `MATCH` = INNER JOIN, `OPTIONAL MATCH` = LEFT JOIN | основне |
| `2_2_aggregate_in_where.cypher` | агрегат у `WHERE` — помилка | основне |
| `2_3_with.cypher` | `WITH ... WHERE` замість `HAVING`, топ-2 | основне |
| `3_1_recommendation.cypher` | рекомендації: перетин замість різниці | основне |
| `3_2_depth.cypher` | `*1..1`, `*1..2`, `*1..3`, `*`, «можливо, ви знайомі» | основне |
| `3_3_shortest_path.cypher` | усі шляхи + `LIMIT 1` проти `shortestPath` | основне |
| `3_4_flights.cypher` | авіарейси: `allShortestPaths`, найдешевший ≠ найкоротший, напрямок | **бонус** |
| `4_1_index.cypher` | `EXPLAIN` до і після індексу | основне |
| `4_2_wrong_index.cypher` | індекс не по тому полю | основне |
| `4_3_profile.cypher` | `PROFILE`, `db hits`, обмеження унікальності | основне |
| `4_4_scale.cypher` | те саме на 100 000 вузлів | **бонус** |
| `0_reset.cypher` | повне очищення бази (`./demo.sh reset`) | службовий |

Бонусні кроки необов'язкові: `3_4_flights` продовжує `3_3` на графі з кількома маршрутами й ціною;
`4_4_scale` показує в цифрах те, що в частині 4 видно лише за назвою оператора.

Реальні виводи нижче — з прогону 22.11.2026 (Neo4j 5.18.1 Community). Рядки
`ready to start consuming query after N ms` прибрано.

---

## Запуск

```bash
./demo.sh up          # Neo4j + перевірка готовності, перший раз ~30 с (образ ~500 МБ)
```

```
$ docker compose up -d --wait
$ docker compose ps --format 'table {{.Name}}\t{{.Status}}\t{{.Ports}}'
NAME      STATUS                   PORTS
neo4j     Up 8 seconds (healthy)   0.0.0.0:7474->7474/tcp, ..., 0.0.0.0:7687->7687/tcp
```

Інші команди:

```bash
./demo.sh cy 2_0_dataset.cypher                    # виконати файл зі scripts/
./demo.sh step 2.0                                 # те саме за номером кроку
./demo.sh q 'MATCH (n) RETURN count(n) AS nodes'   # один запит
./demo.sh sh                                       # інтерактивний cypher-shell, вихід — :exit
./demo.sh reset                                    # видалити все: вузли, зв'язки, індекси
./demo.sh down                                     # зупинити й видалити дані
```

Пам'ять обмежено (heap 512 МБ, page cache 256 МБ): навчальному графу цього досить. Змінні
пам'яті в Neo4j 5 називаються `NEO4J_server_memory_*` (у Neo4j 4 були `NEO4J_dbms_memory_*`).
Якщо порти 7474/7687 зайняті:
`NEO4J_HTTP_PORT=17474 NEO4J_BOLT_PORT=17687 ./demo.sh up`.

---

## Частина 1. Модель даних

### 1_1_create_duplicates — CREATE не перевіряє, чи вузол уже є

```bash
./demo.sh cy 1_1_create_duplicates.cypher
```

```
Added 1 nodes, Set 2 properties, Added 1 labels
Added 1 nodes, Set 2 properties, Added 1 labels
Added 1 nodes, Set 2 properties, Added 1 labels
+-------------+------------------------------------------------------------------+
| alice_count | ids                                                              |
| 3           | ["4:cd61…:0", "4:cd61…:1", "4:cd61…:2"]                          |
```

Три однакові `CREATE` — три різні вузли з трьома різними `elementId`. Для Neo4j це не дублікати,
а три різні людини, які випадково мають однакові властивості. Первинного ключа, як у реляційній
таблиці, тут немає, доки ви не створите обмеження (див. `4_3`).

### 1_2_merge — MERGE: «знайди або створи»

```bash
./demo.sh cy 1_2_merge.cypher
```

```
Deleted 3 nodes
(:Person {name: "Alice", city: "Berlin"})
Added 1 nodes, Set 2 properties, Added 1 labels      ← 1-й MERGE: не знайшов — створив
(:Person {name: "Alice", city: "Berlin"})
Set 1 properties                                      ← 2-й MERGE: знайшов, лише SET
(:Person {name: "Alice", city: "Berlin"})
Set 1 properties                                      ← 3-й MERGE: те саме
| alice_count |
| 1           |
```

**Статистика під результатом показує, що робить `MERGE`:** перший запуск створює вузол, наступні
лише оновлюють властивість. Зверніть увагу, що `MERGE` шукає за **всім** патерном у дужках.
`MERGE (p:Person {name: "Alice", city: "Paris"})` створив би нову Алісу, бо такої немає. Тому в
`MERGE` кладуть лише ключ, а решту властивостей задають через `SET`.

Без індексу чи обмеження на `name` кожен `MERGE` перебирає всіх `Person` (див. `4_4`). При
паралельних записах два `MERGE` можуть встигнути створити два вузли, і від цього захищає тільки
обмеження унікальності.

### 1_3_event_log — подія: вузол чи зв'язок

```bash
./demo.sh cy 1_3_event_log.cypher
```

```
Added 10000 nodes, Set 30000 properties, Added 10000 labels
| action_nodes | relationships |
| 10000        | 0             |
Added 101 nodes, Created 100 relationships, Set 301 properties, Added 101 labels
| users | pages | visited_rels | total_visits |
| 100   | 1     | 100          | 10000        |
| u.id     | p.url        | v.count | v.last_at            |
| "u-0001" | "/dashboard" | 100     | 2024-01-15T12:46:40Z |
Deleted 10101 nodes, Deleted 100 relationships
```

Скрипт створює 10 000 подій від 100 користувачів. Перша таблиця — діагноз: **10 000 вузлів і
нуль зв'язків**. Це таблиця, укладена в граф: жоден запит не зможе «пройти» від однієї дії до іншої, бо ходити нема чим.

Ті самі події, згорнуті в модель `(:User)-[:VISITED {count, last_at}]->(:Page)`, — це 101 вузол і
100 зв'язків, а лічильник зберігає всю інформацію (сума — ті самі 10 000 відвідувань). Тепер у
графі є що обходити: «хто ще відвідував ту саму сторінку, що й u-0001». Сирий потік подій із
часом — задача для time-series бази (тема 10).

Загальне правило: вузлом робимо те, через що ходитимемо; атрибут — властивість; факт про
пару вузлів (скільки разів, коли востаннє) — властивість зв'язку.

---

## Частина 2. Cypher: MATCH, OPTIONAL MATCH, WITH

### 2_0_dataset — навчальний граф

```bash
./demo.sh cy 2_0_dataset.cypher     # спершу очищає ВСЮ базу
```

```
Deleted 10 nodes, Deleted 14 relationships              ← якщо граф уже був
Added 10 nodes, Created 14 relationships, Set 35 properties, Added 10 labels
| label    | nodes |      | rel            | rels |
| "Movie"  | 4     |      | "FRIENDS_WITH" | 5    |
| "Person" | 6     |      | "WATCHED"      | 9    |
```

Увесь граф створює **один** `CREATE`: змінні вузлів (`alice`, `inception`…) живуть до кінця
запиту, тому зв'язки малюємо одразу між ними, без `MATCH`. Якби вузли й зв'язки були в різних
запитах (через `;`), змінні вже зникли б і вузли довелося б шукати заново через `MATCH`.

Дружба: Alice → Bob, Eva, Carol; Bob → Dave; Dave → Henry. Dave не дивився жодного фільму —
на цьому побудовано пастку `2_1`. Подивитися граф картинкою — `MATCH (n) RETURN n` у Browser.

### 2_1_match_inner_join — рядок, що зникає

```bash
./demo.sh cy 2_1_match_inner_join.cypher
```

| `MATCH (p)-[:WATCHED]->(m)` | | `MATCH (p)` + `OPTIONAL MATCH (p)-[:WATCHED]->(m)` | |
| --- | --- | --- | --- |
| Alice | 2 | Alice | 2 |
| Carol | 2 | Carol | 2 |
| Henry | 1 | Henry | 1 |
| — | | **Dave** | **0** |

Людей старше 28 четверо, а перший запит повертає трьох: **`MATCH` вимагає, щоб увесь патерн
існував, тому вузол без зв'язку `WATCHED` випадає, як рядок без пари в INNER JOIN.** `OPTIONAL
MATCH` підставляє `null` замість відсутнього фільму, а `count(m)` не рахує `null` — звідси 0.

### 2_2_aggregate_in_where — агрегат у WHERE

```bash
./demo.sh cy 2_2_aggregate_in_where.cypher
```

```
Invalid use of aggregating function count(...) in this context (line 2, column 7 (offset: 56))
"WHERE count(friend) > 2"
       ^
```

`WHERE` у Cypher належить до `MATCH` і фільтрує кожен знайдений збіг окремо. На цей момент
групування ще не відбулося, тож рахувати нема чого. У SQL тут пишуть `HAVING`, у Cypher —
`WITH` (наступний файл).

### 2_3_with — WITH як труба між етапами

```bash
./demo.sh cy 2_3_with.cypher        # останній запит у файлі падає навмисно
```

```
| p.name  | friend_count |                         ← WITH ... WHERE friend_count > 2
| "Alice" | 3            |

| p.name  | friend_count | movies                        |   ← топ-2, потім другий MATCH
| "Alice" | 3            | ["Interstellar", "Inception"] |
| "Bob"   | 1            | ["The Matrix", "Inception"]   |

| p.name  | friend_count |                         ← хто скільки має друзів
| "Alice" | 3            |
| "Bob"   | 1            |
| "Dave"  | 1            |

| movie           | friends | avg_rating | viewers |   ← довгий конвеєр, 3 етапи
| "The Godfather" | 1       | 5.0        | 2       |
| "The Matrix"    | 1       | 5.0        | 2       |

Variable `friend` not defined (line 3, column 16 (offset: 103))
"RETURN p.name, friend.name"
```

`WITH p, count(friend) AS friend_count` групує по `p` і передає далі лише дві змінні. Після
нього `WHERE` фільтрує вже готовий агрегат. Остання помилка показує другий бік труби: `friend`
у `WITH` не перелічено, тож далі цієї змінної не існує.

Пастка в запиті топ-2: у Bob і Dave **нічия** (по одному другу), а `ORDER BY` лише по
`friend_count`. Яким буде друге місце, вирішує Neo4j, а не ви. Якби він вибрав Dave, другий
`MATCH (p)-[:WATCHED]->(m)` викинув би його (див. `2_1`), і результат мав би **один рядок**
замість двох. Ліки — додати другий ключ сортування: `ORDER BY friend_count DESC, p.name`.

Довгий конвеєр показує, що етапів `MATCH → WITH → WHERE` може бути скільки завгодно: кожен
`WITH` закриває етап і передає далі лише перелічені змінні, кожен `WHERE` після `WITH` фільтрує
вже пораховане. Налагоджувати такий запит зручно частинами: обрізати після будь-якого `WITH` і
поставити `RETURN`.

---

## Частина 3. Обхід графа

### 3_1_recommendation — перетин замість різниці

```bash
./demo.sh cy 3_1_recommendation.cypher
```

| Наївний запит (три `MATCH`) | Правильний (`WHERE NOT`) | `recommended_by` |
| --- | --- | --- |
| Interstellar | The Matrix | 2 |
| Inception | The Godfather | 1 |

Наївний запит повертає саме ті фільми, які Alice **вже бачила** (і які бачив хтось із друзів):
третій `MATCH` — це ще одна вимога, а не виключення. `WHERE NOT (alice)-[:WATCHED]->(m)` — це
патерн-предикат, тобто перевірка «чи існує такий зв'язок», яка нічого не додає до результату.
The Matrix радять двоє (Bob і Carol), The Godfather — одна Carol.

### 3_2_depth — глибина обходу

```bash
./demo.sh cy 3_2_depth.cypher
```

| Патерн | Кого досягає Alice |
| --- | --- |
| `*1..1` | Bob, Eva, Carol |
| `*1..2` | + Dave |
| `*1..3` | + Henry |
| `*` | Bob, Eva, Carol, Dave, Henry |

```
| m.title         | recommended_by | by_whom            |   ← рекомендації з *1..3
| "The Godfather" | 2              | ["Carol", "Henry"] |
| "The Matrix"    | 2              | ["Carol", "Bob"]   |

| you_may_know |                                    ← «можливо, ви знайомі»
| "Dave"       |
```

Один токен у патерні змінює горизонт пошуку, і жодних додаткових JOIN.

Після таблиці глибин ідуть рекомендації з `3_1`, розширені до трьох кроків: Henry теж дивився
The Godfather, і голосів за нього стає два. (З `*1..2` нічого не змінилося б: Dave на відстані 2
нічого не дивився.)

**«Можливо, ви знайомі»** — класична рекомендація в соцмережах: друзі друзів, з якими людина ще
не дружить. `*2` означає рівно два кроки, а `WHERE NOT (alice)-[:FRIENDS_WITH]->(fof)` відкидає
тих, хто вже є прямим другом. `DISTINCT` потрібен, бо запит повертає шляхи: якщо до людини веде
кілька шляхів (кілька спільних друзів), вона з'явилася б кілька разів.

Тут `*` без межі спрацював миттєво, бо граф крихітний і без циклів. На реальному графі кількість
шляхів росте експоненційно з глибиною, тому в продакшені завжди пишуть верхню межу.

### 3_3_shortest_path — усі шляхи проти shortestPath

```bash
./demo.sh cy 3_3_shortest_path.cypher
```

```
| chain                             | hops |     ← усі шляхи, ORDER BY length, LIMIT 1
| ["Alice", "Bob", "Dave", "Henry"] | 3    |
| chain                             | hops |     ← shortestPath, без напрямку
| ["Alice", "Bob", "Dave", "Henry"] | 3    |
| directed_hops | undirected_hops |             ← Henry → Alice
| NULL          | 3               |
```

Результат однаковий, різниця в тому, як він отриманий. Перший запит спершу перелічує всі шляхи,
а потім викидає всі, крім одного. `shortestPath` іде від Alice хвилями (пошук у ширину) і
зупиняється на першому знайденому шляху. На шести вузлах різниці не видно; на мільйоні — це
різниця між мілісекундами і запитом, який не завершується.

Останній запит показує, навіщо прибрали стрілку: від Henry до Alice **за стрілками** шляху
немає (`NULL`), бо всі `FRIENDS_WITH` спрямовані «від Alice». Без стрілки Neo4j ходить по
зв'язку в обидва боки й знаходить шлях з 3 кроків.

---

### 3_4_flights — бонус: коли маршрутів багато

```bash
./demo.sh cy 3_4_flights.cypher
```

У `3_3` між Alice і Henry лише один шлях, тож «усі шляхи» і «найкоротший» там збігаються.
Цей бонусний крок створює **окремий граф — авіарейси** з
Варшави (WAW) до Лісабона (LIS): 9 аеропортів, 12 рейсів, у кожного рейсу є ціна `price`.
Мітка `:Airport` не перетинається з `:Person`, тож решта кроків не зачеплені. Подивитися
картинкою — `MATCH (a:Airport) RETURN a` у Browser.

```
Added 9 nodes, Created 12 relationships, Set 21 properties, Added 9 labels
| route                               | hops | price |   ← 1. усі маршрути
| ["WAW", "MUC", "LIS"]               | 2    | 280   |
| ["WAW", "FRA", "LIS"]               | 2    | 300   |
| ["WAW", "VIE", "MAD", "LIS"]        | 3    | 170   |
| ["WAW", "FRA", "MAD", "LIS"]        | 3    | 250   |
| ["WAW", "BUD", "BGY", "BCN", "LIS"] | 4    | 120   |

| route                 | hops |                         ← 2. усі шляхи + ORDER BY + LIMIT 1
| ["WAW", "FRA", "LIS"] | 2    |

| route                 | hops |                         ← 3. shortestPath
| ["WAW", "MUC", "LIS"] | 2    |

| route                 | hops |                         ← 4. allShortestPaths
| ["WAW", "MUC", "LIS"] | 2    |
| ["WAW", "FRA", "LIS"] | 2    |

| cheapest_route                      | hops | price |   ← 5. найдешевший маршрут
| ["WAW", "BUD", "BGY", "BCN", "LIS"] | 4    | 120   |

| directed_hops | undirected_route      |              ← 6. LIS → WAW
| NULL          | ["LIS", "MUC", "WAW"] |
```

**1. Усі маршрути.** `[a IN nodes(path) | a.code]` перетворює шлях на список кодів, `length(path)` —
кількість **рейсів** (зв'язків), а не аеропортів. `reduce(total = 0, f IN relationships(path) | total + f.price)`
підсумовує ціну по всіх рейсах шляху — як `reduce` у Java Stream.

**2 і 3. Перебір проти `shortestPath`.** Відповідь та сама — 2 перельоти, різниця в тому, як її
отримано. Перший запит перелічує **всі** п'ять маршрутів і викидає чотири. `shortestPath` іде від
WAW хвилями (пошук у ширину): спершу всі аеропорти за 1 рейс, потім за 2 — і на другій хвилі
вже бачить LIS, тож далі не шукає. Тут маршрутів п'ять; на реальній мережі їх мільйони, і це
різниця між мілісекундами і запитом, який не завершується.

Зверніть увагу: маршрутів з двох рейсів **два** (через MUC і через FRA), а повертається один.
Який саме — не гарантовано: на одному прогоні запити 2 і 3 повернули різні маршрути, на
наступному — однаковий. Якщо потрібні всі рівноцінні варіанти — **`allShortestPaths`** (запит 4).

**5. «Найкоротший» ≠ «найдешевший».** `shortestPath` рахує лише кількість кроків і ціни не бачить.
Найдешевший маршрут — **чотири** перельоти лоукостами (три пересадки), 120 проти 280. Тут його знайдено
перебором усіх шляхів з `reduce`; на великому графі так не можна, для зважених шляхів є алгоритм
Дейкстри (тема 9, бібліотека GDS).

**6. Напрямок.** Рейсів з Лісабона назад у графі немає, тож за стрілками шляху немає (`NULL`).
Без стрілки Neo4j ходить по зв'язках в обидва боки — і «летить» рейсами MUC → LIS та WAW → MUC
задом наперед. Шлях знайдено, але він безглуздий. Без напрямку можна обходити лише симетричні
зв'язки: дружбу, сусідство, «з'єднано з».

---

## Частина 4. Продуктивність

### 4_1_index — EXPLAIN до і після індексу

```bash
./demo.sh cy 4_1_index.cypher
```

```
| Operator         | Id | Details                | Estimated Rows |       ← без індексу
| +ProduceResults  |  0 | p                      |              1 |
| +Filter          |  1 | p.name = $autostring_0 |              1 |
| +NodeByLabelScan |  2 | p:Person               |             10 |
Added 1 indexes
| Operator        | Id | Details                                               |   ← з індексом
| +ProduceResults |  0 | p                                                     |
| +NodeIndexSeek  |  1 | RANGE INDEX p:Person(name) WHERE name = $autostring_0 |
```

План читається знизу вгору. Без індексу: взяти всіх `Person` (`NodeByLabelScan`), потім
перевірити ім'я кожного (`Filter`). З індексом: одразу знайти потрібні вузли в індексі
(`NodeIndexSeek`), і фільтр не потрібен. `EXPLAIN` запит не виконує, тому `Total database
accesses: ?`: реальні числа покаже `PROFILE` (`4_3`).

### 4_2_wrong_index — індекс не по тому полю

```bash
./demo.sh cy 4_2_wrong_index.cypher
```

```
| name              | type     | labelsOrTypes | properties | state    |
| "index_343aff4e"  | "LOOKUP" | NULL          | NULL       | "ONLINE" |
| "index_f7700477"  | "LOOKUP" | NULL          | NULL       | "ONLINE" |
| "person_city_idx" | "RANGE"  | ["Person"]    | ["city"]   | "ONLINE" |

MATCH (p:Person {name: "Alice"})  →  NodeByLabelScan + Filter p.name = ...
MATCH (p:Person {city: "Berlin"}) →  NodeIndexSeek RANGE INDEX p:Person(city)
```

Індекс по `city` є, але запит фільтрує по `name`, і план знову такий, як без індексу. Другий
`EXPLAIN` доводить, що індекс робочий: просто він для іншого запиту.

Два індекси `LOOKUP` ви не створювали: Neo4j 5 створює їх за замовчуванням, по одному для міток вузлів і
типів зв'язків. Саме завдяки такому індексу `NodeByLabelScan` бере лише вузли `:Person`, а не всю
базу. Повний перебір усіх вузлів у плані називається `AllNodesScan`.

### 4_3_profile — реальні db hits і обмеження унікальності

```bash
./demo.sh cy 4_3_profile.cypher     # останній запит падає навмисно
```

```
| Operator         | Details                             | Rows | DB Hits |
| +ProduceResults  | `friend.name`                       |    3 |       0 |
| +Projection      | friend.name AS `friend.name`        |    3 |       3 |
| +Filter          | friend:Person                       |    3 |       3 |
| +Expand(All)     | (p)-[anon_0:FRIENDS_WITH]->(friend) |    3 |       6 |
| +Filter          | p.name = $autostring_0              |    1 |       6 |
| +NodeByLabelScan | p:Person                            |    6 |       7 |
Total database accesses: 25

Added 1 constraints
| "person_email_unique" | "RANGE" | ["email"] | "person_email_unique" |
Set 1 properties
Node(0) already exists with label `Person` and property `email` = 'alice@example.com'
```

Сигнал повного перебору видно навіть на шести вузлах: `NodeByLabelScan` віддає
6 рядків, а після `Filter` лишається 1. База перебрала всіх, щоб знайти одну. `Expand(All)` —
це сам обхід графа: від Alice по її зв'язках до трьох друзів, без жодного пошуку по таблиці.

Обмеження `person_email_unique` створило індекс автоматично (колонка `owningConstraint`). Останні
два запити показують, що воно справді працює: друга людина з тим самим email не
створюється.

### 4_4_scale — те саме на 100 000 вузлів

> **Бонус.** Необов'язковий крок, поглиблює частину 4.

```bash
./demo.sh cy 4_4_scale.cypher       # створює й наприкінці видаляє 100 000 вузлів
```

| | Без індексу | З індексом |
| --- | --- | --- |
| Оператор | `NodeByLabelScan` + `Filter` | `NodeIndexSeek` |
| Рядків пройшло через перший крок | 100 006 | 1 |
| Total database accesses | **200 014** | **3** |
| Час (поле `Time`, мс) | 140 | 22 |

Той самий запит `MATCH (p:Person {name: "user_77777"})`. Без індексу кожного з 100 006 вузлів
треба дістати й перевірити його ім'я, звідси два звернення на вузол. З індексом — три звернення
на весь запит. Час у мілісекундах на ноутбуці «гуляє» від запуску до запуску, а `db hits` —
ні, тому порівнювати плани варто саме по них.

Вузли створюються партіями (`CALL { … } IN TRANSACTIONS OF 10000 ROWS`): одна транзакція на
100 000 вузлів тримала б їх усі в пам'яті до коміту.

---

## Після заняття

```bash
./demo.sh down        # зупинити Neo4j і видалити томи з даними
```

## Що забрати із заняття

1. Граф виправдовує себе, коли цінність — у зв'язках. 10 000 вузлів без жодного зв'язку — це
   таблиця, яку дорожче зберігати й важче запитувати.
2. `CREATE` завжди створює. Для сутностей з ключем — `MERGE` по ключу плюс `SET`, а від
   паралельних дублікатів захищає лише обмеження унікальності.
3. `MATCH` вимагає, щоб увесь патерн існував (INNER JOIN). Там, де зв'язку може не бути, —
   `OPTIONAL MATCH`.
4. `WITH` ділить запит на етапи: агрегати фільтруються після нього, і далі живуть тільки
   перелічені змінні.
5. Виключення пишеться як `WHERE NOT (патерн)`, а не як ще один `MATCH`.
6. Глибина обходу — один токен `*1..N`, і верхня межа обов'язкова. Найкоротший шлях —
   `shortestPath`, а не «всі шляхи + `LIMIT 1`».
7. План читається знизу вгору: `NodeByLabelScan` з великим числом рядків над маленьким `Filter`
   означає «потрібен індекс по цьому полю».

Найчастіша помилка на практиці — не синтаксис, а модель: граф, у якому немає зв'язків, що несуть
смисл, жоден індекс не врятує.
