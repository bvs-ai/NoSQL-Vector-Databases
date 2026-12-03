// Крок 4.1. EXPLAIN до і після індексу.
// Запуск: ./demo.sh cy 4_1_index.cypher
// Дивимось на оператор у плані: NodeByLabelScan → NodeIndexSeek.
DROP INDEX person_name_idx IF EXISTS;
DROP INDEX person_city_idx IF EXISTS;

EXPLAIN
MATCH (p:Person {name: "Alice"})
RETURN p;

CREATE INDEX person_name_idx IF NOT EXISTS FOR (p:Person) ON (p.name);
CALL db.awaitIndexes(60);

EXPLAIN
MATCH (p:Person {name: "Alice"})
RETURN p;
