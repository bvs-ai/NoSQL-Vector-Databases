// Крок 1.1. CREATE не перевіряє, чи вузол уже існує.
// Запуск: ./demo.sh cy 1_1_create_duplicates.cypher
// Очікуємо: alice_count = 3 — три запуски CREATE дали три різні вузли «Alice».
MATCH (p:Person {name: "Alice"}) DETACH DELETE p;

CREATE (:Person {name: "Alice", city: "Berlin"});
CREATE (:Person {name: "Alice", city: "Berlin"});
CREATE (:Person {name: "Alice", city: "Berlin"});

MATCH (p:Person {name: "Alice"})
RETURN count(p) AS alice_count, collect(elementId(p)) AS ids;
