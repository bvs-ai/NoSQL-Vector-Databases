// Крок 4.2. Індекс по city не допомагає фільтру по name.
// Запуск: ./demo.sh cy 4_2_wrong_index.cypher
CREATE INDEX person_city_idx IF NOT EXISTS FOR (p:Person) ON (p.city);
DROP INDEX person_name_idx IF EXISTS;
CALL db.awaitIndexes(60);

SHOW INDEXES YIELD name, type, labelsOrTypes, properties, state;

EXPLAIN
MATCH (p:Person {name: "Alice"})
RETURN p;

// А фільтр по city цей індекс використовує.
EXPLAIN
MATCH (p:Person {city: "Berlin"})
RETURN p;
