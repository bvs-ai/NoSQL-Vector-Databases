# NoSQL & Vector Databases — демо до лекцій

Практичні приклади до курсу. Одна папка — одна лекція, у кожній свій `README.md`:
що запустити і що побачити.

| Лекція | Тема | Папка |
| --- | --- | --- |
| 1 | Вступ до NoSQL, CAP і PACELC на кластері MongoDB | [`01_lecture_intro_nosql_cap`](01_lecture_intro_nosql_cap/) |
| 2 | Основи MongoDB: CRUD, геопошук, індекси, агрегації, транзакції (практика ScooterShare) | [`02_lecture_mongodb_scootershare`](02_lecture_mongodb_scootershare/) |
| 3 | MongoDB: реплікація і write concern, транзакції, шардування | [`03_mongodb_transactions_shards`](03_mongodb_transactions_shards/) |
| 4 | Wide-column на прикладі Apache HBase: Shell, happybase, Row Key і hotspotting, версії і TTL ([завдання для самостійної роботи](04_wide_column_hbase/TASKS.md)) | [`04_wide_column_hbase`](04_wide_column_hbase/) |
| 5 | Key-value на прикладі Redis: базові команди, Sorted Set і HyperLogLog, Pub/Sub і Streams, Sentinel | [`05_key_value_databases`](05_key_value_databases/) |
| 6 | Вступ до векторних БД: ембединги й метрики, Chroma, Qdrant (фільтри, HNSW проти точного пошуку), Pinecone | [`06_vector_databases_intro`](06_vector_databases_intro/) |
| 7 | Векторний пошук: ANN-індекси у FAISS (HNSW, IVF, PQ), chunking, гібридний пошук (BM25, RRF, Qdrant) | [`07_vector_databases_continued`](07_vector_databases_continued/) |
| 8 | Вступ до графових БД на прикладі Neo4j: `CREATE` і `MERGE`, Cypher (`MATCH`, `OPTIONAL MATCH`, `WITH`), шляхи змінної довжини і `shortestPath`, індекси, `EXPLAIN` і `PROFILE` | [`08_graph_databases_intro`](08_graph_databases_intro/) |
| 9 | Графові БД, продовження (Neo4j + APOC + GDS): схема під запити, супер-вузли і `PROFILE`, вузли-агрегатори й лічильник, APOC (`periodic.iterate`, `load.json`, тригери), GDS (PageRank, Дейкстра) | [`09_graph_databases_continued`](09_graph_databases_continued/) |
| 10 | Бази часових рядів: InfluxDB 2 і InfluxDB 3 поруч — Line Protocol і кардинальність, вікна (tumbling, sliding) на Flux і SQL, Grafana, downsampling через Task | [`10_time_series_databases`](10_time_series_databases/) |

## Що потрібно

- Docker і Docker Compose (на Windows/macOS — Docker Desktop).
- На Windows скрипти `./lab.sh` / `./demo.sh` запускайте з Git Bash або WSL.

Кожне демо піднімається однією командою (`./lab.sh up` або `./demo.sh up` — див. README лекції)
і прибирається відповідною командою `down`.
