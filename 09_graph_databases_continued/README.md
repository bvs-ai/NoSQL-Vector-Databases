# Лекція 9. Практика: графові БД, продовження (Neo4j + APOC + GDS)

Чотири частини: проєктування схеми (ребра з властивостями замість
проміжних таблиць), супер-вузли та планувальник запитів, APOC (батчі, імпорт JSON, тригери) і
GDS (PageRank, Дейкстра).

Середовище — один контейнер Neo4j 5.18 Community з плагінами APOC і Graph Data Science.
Плагіни Neo4j завантажує з інтернету при першому старті, тому **перший `up` потребує мережі**.
Вивід детермінований, крім частини 3.3 (зовнішній API) і рядка `timeTaken`. Запити можна виконувати
двома способами:

- **у Neo4j Browser** — `http://localhost:7474`, логін `neo4j`, пароль `secret12345`. Так іде
  заняття: Browser малює граф і план запиту. Файли з кількома запитами (через `;`) у Browser
  виконуються, якщо в налаштуваннях увімкнено *Enable multi statement query editor*;
- **з терміналу** — `./demo.sh cy <файл>` виконує файл зі `scripts/` у `cypher-shell`. Так
  отримано всі виводи нижче.

Кожна команда `./demo.sh` — це одна звичайна команда `docker`: скрипт спершу друкує її (рядок з
`$`), а потім виконує. На Windows запускайте з WSL або Git Bash.

| Файл | Що показує | Статус |
| --- | --- | --- |
| `1_1_naive.cypher` | наївне перенесення ER-схеми, вузол `OrderItem` | основне |
| `1_2_edge_props.cypher` | `qty`/`unit_price` на ребрі, друга мітка `:Premium` | основне |
| `2_1_supernode.cypher` | знаменитість + 10 000 підписників, пошук за ступенем | основне |
| `2_2_profile.cypher` | `PROFILE` без індексу | основне |
| `2_3_index.cypher` | індекс, переписаний запит, `USING INDEX` | основне |
| `2_4_three_celebs.cypher` | три знаменитості — чи «передумав» планувальник | основне |
| `2_5_groups.cypher` | вузол-агрегатор `Group` | основне |
| `2_6_counter.cypher` | денормалізований лічильник | основне |
| `3_0_dataset.cypher` | дані для частини 3 | основне |
| `3_1_apoc_check.cypher` | `apoc.meta.stats` | основне |
| `3_2_batch_update.cypher` | `SET` проти `apoc.periodic.iterate` | основне |
| `3_3_load_json.cypher` | `apoc.load.json` з публічного API | основне |
| `3_4_trigger.cypher` | тригер на лічильник, пауза | основне |
| `3_5_trigger_install.cypher` + `3_5_trigger_check.cypher` | актуальний API тригерів APOC 5 | **бонус** |
| `3_6_trigger_small_node.cypher` + `3_6_check.cypher` | той самий тригер на «малому» вузлі — помилка | **бонус** |
| `4_1_pagerank.cypher` | GDS: проекція → PageRank stream/write/stats → drop | основне |
| `4_2_dijkstra.cypher` | Дейкстра проти `shortestPath` | основне |
| `0_reset.cypher` | повне очищення (`./demo.sh reset`) | службовий |

Бонуси (`3_5`, `3_6`) беруться останніми і за бажанням:

| Бонус | Про що | Кому |
| --- | --- | --- |
| `3_5_*` | `apoc.trigger.install` у базі `system`, інкрементний лічильник `+1` | хто писатиме тригери на Neo4j 5 |
| `3_6_*` | чому тригер `phase: "after"` падає на вузлі з малою кількістю ребер | хто хоче зрозуміти блокування |

Реальні виводи — з прогону 22.11.2026 (Neo4j 5.18.1 Community, APOC 5.18.0, GDS 2.6.9). Рядки
`ready to start consuming query after N ms` прибрано, плани `PROFILE` скорочено до колонок
`Operator / Estimated Rows / Rows / DB Hits`.

---

## Запуск

```bash
./demo.sh up          # Neo4j + APOC + GDS; перший раз ~20–60 с (образ ~500 МБ + плагіни ~50 МБ)
./demo.sh plugins     # перевірка, що плагіни підключились
```

```
$ docker compose ps --format 'table {{.Name}}\t{{.Status}}\t{{.Ports}}'
NAME      STATUS                    PORTS
neo4j     Up 21 seconds (healthy)   0.0.0.0:7474->7474/tcp, ..., 0.0.0.0:7687->7687/tcp
$ docker exec -i neo4j cypher-shell -u neo4j -p secret12345 --format plain 'RETURN apoc.version() AS apoc, gds.version() AS gds'
apoc, gds
"5.18.0", "2.6.9"
```

Інші команди:

```bash
./demo.sh cy 2_2_profile.cypher        # виконати файл зі scripts/
./demo.sh step 2.2                      # те саме за номером кроку (3.0, 3.5, 3.6 — з reset/кількома файлами)
./demo.sh q 'MATCH (n) RETURN count(n)' # один запит
./demo.sh sys 3_5_trigger_install.cypher # файл у базі system (тригери APOC 5)
./demo.sh sh                            # інтерактивний cypher-shell (:exit — вийти)
./demo.sh reset                         # усе видалити: вузли, індекс, тригери, проекції GDS
./demo.sh down                          # зупинити й видалити дані
```

Пам'ять: heap до 1 ГБ + page cache 512 МБ. Якщо зайняті порти 7474/7687 (наприклад,
запущене демо лекції 8 — у нього той самий `container_name: neo4j`), спершу зупиніть його.

---

## Частина 1. Проєктування схеми: від ER-діаграми до графу

### 1_1_naive — механічне перенесення

```bash
./demo.sh cy 1_1_naive.cypher
```

```
Added 5 nodes, Created 4 relationships, Set 13 properties, Added 5 labels
+--------------------------------------------------------------+
| chain                                                 | hops |
+--------------------------------------------------------------+
| ["User", "Order", "OrderItem", "Product", "Category"] | 4    |
+--------------------------------------------------------------+
```

Таблиця → мітка, рядок → вузол, зовнішній ключ → ребро. У Browser видно ланцюжок із п'яти вузлів.
`OrderItem` — артефакт нормалізації: до нього ніхто не звертається напряму, він лише додає
зайвий «стрибок» між замовленням і товаром.

### 1_2_edge_props — дані зв'язку на ребрі

```bash
./demo.sh cy 1_2_edge_props.cypher
```

```
Added 9 nodes, Created 14 relationships, Set 38 properties, Added 9 labels
+----------------------------+
| p.title      | total_spent |
+----------------------------+
| "Laptop Pro" | 1299        |
| "Monitor 4K" | 998         |
| "Headphones" | 199         |
+----------------------------+
...
| "Alice" | ["User", "Premium"] |
```

`qty` і `unit_price` тепер властивості ребра `INCLUDES`, і запит «що купила Alice і на скільки»
читається як речення. **Правило: атрибути зв'язку — на ребро; проміжний вузол потрібен лише тоді,
коли в нього є власні зв'язки** (наприклад, `Review`, який перевіряв `Moderator`). Наприкінці —
правило 3 з кроку 3: статус «преміум» — друга мітка, а не окремий вузол.

---

## Частина 2. Супер-вузли: виявлення і лікування

Частина 2 іде **після частини 1 без очищення**: Alice і Bob теж мають мітку
`User`, тому підписників не 10 000, а 10 002.

### 2_1_supernode — знаменитість із 10 000 підписників

```bash
./demo.sh cy 2_1_supernode.cypher
```

```
Added 10000 nodes, Set 20000 properties, Added 10000 labels
Created 10002 relationships
+--------------------------------------------+
| labels(n)     | n.name            | degree |
+--------------------------------------------+
| ["Celebrity"] | "Popular Account" | 10002  |
+--------------------------------------------+
```

`COUNT{(n)--()}` — ступінь вузла. Супер-вузол знаходиться одним запитом.

### 2_2_profile — план без індексу

```bash
./demo.sh cy 2_2_profile.cypher
```

| Operator | Estimated Rows | Rows | DB Hits |
| --- | --- | --- | --- |
| NodeByLabelScan `:Celebrity` | 10 | 1 | 2 |
| Filter `name = …` | 1 | 1 | 1 |
| Expand(All) `<-[:FOLLOWS]-` | **500** | **10 002** | 10 004 |
| Filter `country = … AND :User` | 25 | 3 333 | 13 337 |
| EagerAggregation → `3333` | 1 | 1 | 0 |

`Total database accesses: 23344, total allocated memory: 88`

План читається знизу вгору. Neo4j стартує з єдиного вузла `Celebrity` і розгортає всі його
ребра. Подивіться на `Expand(All)`: **планувальник очікував 500 рядків, а отримав 10 002**. Він
не знає, що саме цей вузол — супер-вузол.

### 2_3_index — індекс, переписаний запит, `USING INDEX`

```bash
./demo.sh cy 2_3_index.cypher
```

| Варіант | План | DB Hits | Пам'ять |
| --- | --- | --- | --- |
| переписаний запит «з користувачів» | той самий, що в 2_2 (індекс не задіяний) | 23 344 | 88 Б |
| `USING INDEX follower:User(country)` | `NodeIndexSeek` + `Expand(All)` + `NodeHashJoin` | 13 341 | 1 833 744 Б |

```
| +NodeHashJoin     |  2 | follower                              |  250 |  3333 |     0 | 1833656 |
| | +NodeIndexSeek  |  3 | RANGE INDEX follower:User(country) ... | 5000 |  3333 |  3334 |
| +Expand(All)      |  4 | (anon_1)<-[anon_0:FOLLOWS]-(follower)  |  500 | 10002 | 10004 |
```

Переписування запиту нічого не змінило: Cypher декларативний, порядок `MATCH` — не план.
Примусовий індекс прибрав дорогий фільтр за `country` (−43 % звернень), але `Expand(All)` по всіх
10 002 ребрах лишився, а хеш-таблиця на 3 333 користувачі коштувала 1,8 МБ. Від супер-вузла
підказка не рятує.

### 2_4_three_celebs — три знаменитості

```bash
./demo.sh cy 2_4_three_celebs.cypher
```

Другий запит — **без фільтра за ім'ям** (`MATCH (:Celebrity)<-[:FOLLOWS]-…`):

| Operator | Estimated Rows | Rows | DB Hits |
| --- | --- | --- | --- |
| NodeIndexSeek `User(country)` | 5 000 | 3 333 | 3 334 |
| Expand(All) `-[:FOLLOWS]->` | 15 000 | 9 999 | 13 332 |
| Filter `:Celebrity` | 15 000 | 9 999 | 9 999 |
| → `9999` |  |  | **26 665** |

Тут план справді стартує з індексу. Але контрольний запуск **першого** запиту (з
`{name: "Popular Account"}`) уже після появи трьох знаменитостей показує старий план:

```
| +Expand(All)      |  3 | (anon_0)<-[anon_1:FOLLOWS]-(follower) | 1500 | 10002 | 10004 |
| +Filter           |  4 | anon_0.name = $autostring_0           |    1 |     1 |     3 |
| +NodeByLabelScan  |  5 | anon_0:Celebrity                      |   10 |     3 |     4 |
Total database accesses: 23348
```

Тобто планувальник «передумав» не через нову статистику, а тому, що запит інший: без фільтра за
ім'ям `Celebrity` перестав бути вибірковою точкою входу. Оцінка `Expand` виросла з 500 до 1 500 —
статистика оновилася, але для запиту з ім'ям `Celebrity` однаково виглядає найдешевшим стартом.

### 2_5_groups — лікування: вузол-агрегатор

```bash
./demo.sh cy 2_5_groups.cypher
```

```
+------------------------------------------+
| label       | name              | degree |
+------------------------------------------+
| "Group"     | "US"              | 6668   |
| "Group"     | "DE"              | 3334   |
| "Celebrity" | "Popular Account" | 2      |
+------------------------------------------+
```

| Operator | Estimated Rows | Rows | DB Hits |
| --- | --- | --- | --- |
| DirectedRelationshipTypeScan `-[:FOLLOWS]->` | 3 | 2 | 3 |
| Filter `country = "DE"`, `name = …` | 0 | 1 | 5 |
| Expand(All) `<-[:MEMBER_OF]-` | 8 | 3 333 | 3 336 |
| Filter `:User` | 8 | 3 333 | 3 333 |
| → `3333` |  |  | **6 677** (88 Б) |

Модель будується з нуля (файл спершу очищує базу — інакше лишилися б старі прямі `FOLLOWS`). У
`Celebrity` тепер 2 ребра, а розгортаються рівно 3 333 ребра німецької групи: **6 677 звернень
проти 23 344 — у 3,5 раза менше, без жодних підказок**. Великими стали групи, але їх ніхто не
розгортає «наосліп»: потрібна група відома заздалегідь.

### 2_6_counter — денормалізований лічильник

```bash
./demo.sh cy 2_6_counter.cypher
```

```
| c.follower_count |
| 10000            |
...
| +Projection      |  1 | c.follower_count AS `c.follower_count` | 1 | 1 | 1 |
| +Filter          |  2 | c.name = $autostring_0                 | 1 | 1 | 1 |
| +NodeByLabelScan |  3 | c:Celebrity                            | 10 | 1 | 2 |
Total database accesses: 4
```

Після 2_5 прямих ребер `User → Celebrity` немає, тому лічильник рахуємо через групи — 10 000.
Читання лічильника — 4 звернення (знайти вузол + прочитати властивість) проти 23 344 у 2_2. Ціна — ті самі дані у двох місцях (див. 3_4).

---

## Частина 3. APOC: операційні завдання

```bash
./demo.sh reset && ./demo.sh cy 3_0_dataset.cypher   # знову пряма модель: 10 000 FOLLOWS
```

```
| c.name            | c.follower_count |
| "Popular Account" | 10000            |
```

Навіщо `3_0`: після моделі з групами (2_5) прямих ребер `User → Celebrity` немає, і тригер із
3_4 рахував би лічильник неправильно.

### 3_1_apoc_check — APOC на місці

```bash
./demo.sh cy 3_1_apoc_check.cypher
```

```
| labels                      | relTypesCount    |
| {User: 10000, Celebrity: 1} | {FOLLOWS: 10000} |
```

### 3_2_batch_update — один великий `SET` проти батчів

```bash
./demo.sh cy 3_2_batch_update.cypher
```

```
Set 10000 properties
+---------------------------------+
| batches | total | errorMessages |
+---------------------------------+
| 1       | 0     | {}            |
+---------------------------------+
+--------------------------------------------------------------------------------------+
| batches | total | timeTaken | committedOperations | failedOperations | errorMessages |
+--------------------------------------------------------------------------------------+
| 10      | 10000 | 0         | 10000               | 0                | {}            |
+--------------------------------------------------------------------------------------+
```

Перший `MATCH (u:User) SET u.score = 0` — одна транзакція на все. На 10 000 вузлах це
непомітно; на мільйонах усі зміни тримаються в пам'яті до commit — ризик OutOfMemoryError.

Зверніть увагу на `total: 0`: якщо виконати кроки по черзі, великий `SET` уже проставив
`score` усім, і `WHERE u.score IS NULL` не знаходить нікого. Тому той самий виклик на
новому полі `level`: **10 батчів по 1 000, кожен — окрема транзакція**. `parallel: false` —
для записів: паралельні батчі можуть блокувати одні й ті самі вузли.

**Бонус: те саме без APOC.** Наприкінці файлу — вбудований Cypher (Neo4j 4.4+):

```cypher
MATCH (u:User) WHERE u.tier IS NULL
CALL {
  WITH u
  SET u.tier = "basic"
} IN TRANSACTIONS OF 1000 ROWS;
```

```
0 rows
Set 10000 properties
| users | with_tier |
| 10000 | 10000     |
```

Кожні 1 000 рядків — окрема транзакція, як у `apoc.periodic.iterate`, але без плагіна, і запит
пишеться звичайним Cypher, а не рядками. Обмеження: лише в auto-commit транзакції. У
cypher-shell без `:begin` так і є; у Neo4j Browser запит починають з `:auto`; у драйвері —
`session.run`, а не `executeWrite`. Усередині явної транзакції Neo4j відмовить:

```
A query with 'CALL { ... } IN TRANSACTIONS' can only be executed in an implicit transaction,
but tried to execute in an explicit transaction.
```

Коли що: `IN TRANSACTIONS` — стандарт мови, працює і там, де APOC немає. `apoc.periodic.iterate`
— коли APOC уже є і потрібні паралельні батчі, повтори (`retries`) чи детальна статистика.

### 3_3_load_json — дані із зовнішнього API

```bash
./demo.sh cy 3_3_load_json.cypher     # потрібен інтернет: jsonplaceholder.typicode.com
```

```
| value.id | value.name         | value.email                 |
| 1        | "Leanne Graham"    | "Sincere@april.biz"         |
| 2        | "Ervin Howell"     | "Shanna@melissa.tv"         |
...
| imported |
| 10       |
Added 10 nodes, Set 40 properties, Added 10 labels
| u.name             | u.city          |
| "Leanne Graham"    | "Gwenborough"   |
...
```

Один виклик: HTTP-запит, розбір JSON і `MERGE` у граф. `MERGE` за `id` робить імпорт
ідемпотентним: повторний запуск не створить дублікатів.

### 3_4_trigger — лічильник, який оновлюється сам

```bash
./demo.sh cy 3_4_trigger.cypher
```

```
| c.follower_count |
| 10000            |          ← до нового підписника
Added 1 nodes, Created 1 relationships, Set 2 properties, Added 1 labels
| c.follower_count |
| 10001            |          ← тригер перерахував
| name                    | paused |
| "update-follower-count" | FALSE  |
| "update-follower-count" | TRUE   |    ← pause
| counter | real_followers |
| 10001   | 10002          |            ← підписка під час паузи
| "update-follower-count" | FALSE  |    ← resume
```

Тригер спрацьовує після commit транзакції, яка створила `FOLLOWS`, і записує нове значення.
Поки тригер на паузі, лічильник **розходиться** з реальною кількістю ребер — це і є
ціна денормалізації з 2_6. Наприкінці файл видаляє тригер, щоб він не заважав частині 4.

Дві речі, які варто знати:

- `apoc.trigger.add / pause / resume / remove` у APOC 5 позначені як **deprecated** (див. бонус 3_5);
- тригер перераховує всі 10 000 ребер на кожну нову підписку — тобто сам щоразу обходить
  супер-вузол. Інкрементний варіант `+1` — у 3_5.

### 3_5 — бонус: тригери в APOC 5 (`apoc.trigger.install`)

> **Бонус.** Поглиблює крок 3.4. Можна пропустити: основна лінія лекції від цього не постраждає.

```bash
./demo.sh sys 3_5_trigger_install.cypher   # встановити тригер (виконується в базі system)
./demo.sh cy 3_5_trigger_check.cypher      # через кілька секунд: нова підписка → лічильник +1
```

```
| name                 | paused |
| "follower-count-inc" | FALSE  |
...
| before |
| 10001  |
| after | real_followers |
| 10002 | 10003          |
```

Новий API: процедура виконується в базі `system`, першим аргументом — ім'я бази. Тригер
застосовується не одразу, а після перечитування (`apoc.trigger.refresh`; типово 60 с, у нашому
`docker-compose.yml` — 2 с). Фаза `afterAsync` — окрема транзакція в окремому потоці; її радить
документація APOC для записів.

`+1` дешевший за повний перерахунок, але **не виправляє вже накопичене розходження** з 3_4:
лічильник 10 002 при 10 003 реальних ребрах. Інкрементні лічильники потребують періодичної звірки.

### 3_6 — бонус: тригер `after` на «малому» вузлі

> **Бонус.** Поглиблює крок 3.4. Можна пропустити.

```bash
./demo.sh reset
./demo.sh cy 3_6_trigger_small_node.cypher   # 10 підписників + тригер із 3_4 + нова підписка
./demo.sh cy 3_6_check.cypher                # що реально записалось
```

```
Added 11 nodes, Created 10 relationships, Set 12 properties, Added 11 labels
| "update-follower-count" |
Unable to complete transaction.
...
| counter | real_followers |
| 0       | 11             |
```

Той самий тригер, що в 3_4, але знаменитість має 10 підписників. Клієнт отримав помилку,
**хоча ребро записане** (11 реальних підписників), а лічильник не оновився. У журналі Neo4j:
`can't acquire ExclusiveLock ... on NODE ... that is committing on the same thread`.

Тригер `after` виконується в тому самому потоці, поки транзакція, що створила ребро, ще тримає
блокування вузла `Celebrity`. У 3_4 це не проявилось, бо в супер-вузла понад 50 ребер: Neo4j
зберігає такий вузол як *dense node* і блокує при новому ребрі не сам вузол, а групу ребер. На
прогоні: 50 наявних ребер — помилка, 51 — працює. Для записів у тригері — `afterAsync` (3_5).

---

## Частина 4. GDS: графові алгоритми

### 4_1_pagerank — проекція → PageRank → drop

```bash
./demo.sh cy 4_1_pagerank.cypher
```

```
| name                                         |
| "gds.allShortestPaths.delta.mutate"          |      ← gds.list(): GDS підключено
...
| name    | in_degree | known_by          |        ← хто на кого посилається
| "Alice" | 2         | ["Dave", "Carol"] |
| "Bob"   | 2         | ["Alice", "Eve"]  |
| "Carol" | 2         | ["Dave", "Bob"]   |
| "Eve"   | 1         | ["Frank"]         |
| "Dave"  | 0         | []                |
| "Frank" | 0         | []                |
| graphName     | nodeCount | relationshipCount |
| "socialGraph" | 6         | 7                 |
| name    | score  |                              ← stream
| "Bob"   | 1.7924 |
| "Carol" | 1.7257 |
| "Alice" | 1.6719 |
| "Eve"   | 0.2775 |
| "Dave"  | 0.15   |
| "Frank" | 0.15   |
| nodePropertiesWritten | ranIterations |        ← write
| 6                     | 20            |
| ranIterations | didConverge | min  | max    |  ← stats
| 20            | FALSE       | 0.15 | 1.7924 |
| graphName     | memoryUsage |
| "socialGraph" | "290 KiB"   |
| dropped       |
| "socialGraph" |
```

У Alice, Bob і Carol однаково по два вхідні зв'язки, а PageRank у них різний: **найвищий у Bob**.
Вузол ділить свій рейтинг порівну між вихідними зв'язками. Alice і Eve мають по одному вихідному
зв'язку — і обидві віддають Bob усе. Alice і Carol, крім голосів одна одної по колу, отримують лише
по половині слабкого голосу Dave. У Dave два вихідні зв'язки, але вхідних нема, тому
він отримує лише базову частку `1 − 0,85 = 0,15`; так само Frank. Важить якість голосів, а не
їхня кількість.

Три режими: `stream` — результат у запит, база не змінюється; `write` — властивість
`pageRankScore` на вузлах; `stats` — лише зведення. `didConverge: FALSE` — алгоритм зупинився на
ліміті `maxIterations` (типово 20), а не за точністю; для 6 вузлів порядок уже стабільний.
Проекція займала 290 KiB — у RAM до `gds.graph.drop` або перезапуску.

### 4_2_dijkstra — найкоротший шлях з вагами

```bash
./demo.sh cy 4_2_dijkstra.cypher
```

```
| km     | route                            |                  ← Dijkstra
| 1150.0 | ["Berlin", "Frankfurt", "Paris"] |
| route                            | hops | km   |           ← Cypher shortestPath
| ["Berlin", "Frankfurt", "Paris"] | 2    | 1150 |
...                                                        ← пряма дорога 900 км
| km    | route               |
| 900.0 | ["Berlin", "Paris"] |
...                                                        ← пряма дорога 1500 км
| "Cypher shortestPath" | ["Berlin", "Paris"]              | 1500   |
| "GDS Dijkstra"        | ["Berlin", "Frankfurt", "Paris"] | 1150.0 |
```

Через Франкфурт 550 + 600 = 1 150 км, через Кельн 550 + 200 + 500 = 1 250 км — Дейкстра обирає
перше. На вихідному графі `shortestPath` випадково дає той самий маршрут: два ребра — і мінімум
кроків, і мінімум кілометрів. Пряма дорога 900 км теж нічого не розводить.

Різницю видно, коли пряма дорога — 1 500 км: **`shortestPath` бере одне ребро і 1 500 км,
Дейкстра — два ребра і 1 150 км**. Ще одна деталь: проекція — знімок даних, після зміни ребер
її треба створити заново (файл так і робить).

---

## Прибирання

```bash
./demo.sh down    # зупинити контейнер і видалити volumes (дані, логи, плагіни)
```

## Що забрати із заняття

1. Граф проєктують від запитів, а не від нормалізації: атрибути зв'язку — на ребро, проміжний
   вузол — лише коли в нього є власні зв'язки.
2. Супер-вузол знаходиться одним запитом за ступенем, а його ціну показує тільки `PROFILE`:
   оцінка 500 рядків проти реальних 10 002.
3. Ні переписаний запит, ні `USING INDEX` не прибирають розгортання всіх ребер супер-вузла. Лікує
   модель: вузол-агрегатор (6 677 звернень замість 23 344) або денормалізований лічильник.
4. Денормалізація означає дані у двох місцях; тригер на паузі чи збій — і вони розходяться.
5. Масові зміни — батчами через `apoc.periodic.iterate`; перевіряйте `total`, а не лише відсутність помилок.
6. Тригери APOC 5 — через `apoc.trigger.install` у базі `system`; для записів — `afterAsync`.
7. GDS: `project → algorithm → drop`. PageRank рахує вагу «голосів», Дейкстра — вагу ребер,
   `shortestPath` — лише кількість ребер.

Найчастіша помилка на практиці — лікувати супер-вузол підказками планувальнику замість того,
щоб змінити модель даних.
