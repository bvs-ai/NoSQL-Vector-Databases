// Крок 1.3. Вузол, властивість чи зв'язок: подія як вузол (антипатерн) проти зв'язку з лічильником.
// Запуск: ./demo.sh cy 1_3_event_log.cypher
MATCH (n) WHERE n:Action OR n:User OR n:Page DETACH DELETE n;

// АНТИПАТЕРН: кожна дія — окремий вузол без зв'язків. Створимо 10 000 таких «рядків логу»
// від 100 користувачів.
UNWIND range(1, 10000) AS i
CREATE (:Action {user_id: "u-" + right("000" + toString(i % 100 + 1), 4),
                 event: "login",
                 ts: datetime("2024-01-15T10:00:00Z") + duration({seconds: i})});

MATCH (a:Action)
OPTIONAL MATCH (a)-[r]-()
RETURN count(DISTINCT a) AS action_nodes, count(r) AS relationships;

// ПРАВИЛЬНО: користувач і сторінка — вузли, відвідування — зв'язок з лічильником.
// Ті самі 10 000 подій згортаються у 100 зв'язків VISITED.
MATCH (a:Action)
WITH a.user_id AS uid, count(*) AS visits, max(a.ts) AS last_at
MERGE (u:User {id: uid})
MERGE (p:Page {url: "/dashboard"})
MERGE (u)-[v:VISITED]->(p)
SET v.count = visits, v.last_at = last_at;

MATCH (u:User)-[v:VISITED]->(p:Page)
RETURN count(DISTINCT u) AS users, count(DISTINCT p) AS pages,
       count(v) AS visited_rels, sum(v.count) AS total_visits;

MATCH (u:User {id: "u-0001"})-[v:VISITED]->(p:Page)
RETURN u.id, p.url, v.count, v.last_at;

// Прибираємо, щоб не заважало наступним частинам.
MATCH (n) WHERE n:Action OR n:User OR n:Page DETACH DELETE n;
