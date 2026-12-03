// Крок 1.2. MERGE = «знайди або створи».
// Запуск: ./demo.sh cy 1_2_merge.cypher
// Очікуємо: alice_count = 1 після трьох запусків MERGE.
MATCH (p:Person {name: "Alice"}) DETACH DELETE p;

MERGE (p:Person {name: "Alice"}) SET p.city = "Berlin" RETURN p;
MERGE (p:Person {name: "Alice"}) SET p.city = "Berlin" RETURN p;
MERGE (p:Person {name: "Alice"}) SET p.city = "Berlin" RETURN p;

MATCH (p:Person {name: "Alice"})
RETURN count(p) AS alice_count;
