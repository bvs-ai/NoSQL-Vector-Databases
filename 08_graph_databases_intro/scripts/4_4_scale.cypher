// Крок 4.4 (бонус). Індекси в масштабі: 100 000 людей. PROFILE без індексу і з індексом.
// Запуск: ./demo.sh cy 4_4_scale.cypher   (наприкінці прибирає згенеровані вузли)
DROP INDEX person_name_idx IF EXISTS;

// 100 000 вузлів :Person партіями по 10 000 (одна велика транзакція з'їла б heap).
UNWIND range(1, 100000) AS i
CALL { WITH i CREATE (:Person {name: "user_" + i, age: 18 + i % 60, bulk: true}) }
IN TRANSACTIONS OF 10000 ROWS;

MATCH (p:Person) RETURN count(p) AS persons;

PROFILE
MATCH (p:Person {name: "user_77777"})
RETURN p.name, p.age;

CREATE INDEX person_name_idx IF NOT EXISTS FOR (p:Person) ON (p.name);
CALL db.awaitIndexes(120);

PROFILE
MATCH (p:Person {name: "user_77777"})
RETURN p.name, p.age;

// Прибираємо згенеровані вузли; індекс лишаємо.
MATCH (p:Person {bulk: true})
CALL { WITH p DELETE p } IN TRANSACTIONS OF 10000 ROWS;
