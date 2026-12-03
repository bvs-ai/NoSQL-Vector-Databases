// Крок 4.3. PROFILE: реальні db hits і rows.
// Запуск: ./demo.sh cy 4_3_profile.cypher
// Без індексу по name (після 4_2) — NodeByLabelScan.
PROFILE
MATCH (p:Person {name: "Alice"})-[:FRIENDS_WITH]->(friend:Person)
RETURN friend.name;

// Обмеження унікальності створює індекс саме.
CREATE CONSTRAINT person_email_unique IF NOT EXISTS
FOR (p:Person) REQUIRE p.email IS UNIQUE;

SHOW INDEXES YIELD name, type, properties, owningConstraint;

// Обмеження реально захищає від дубліката: другий запит упаде з помилкою.
MATCH (p:Person {name: "Alice"}) SET p.email = "alice@example.com";
CREATE (:Person {name: "Alice2", email: "alice@example.com"});
