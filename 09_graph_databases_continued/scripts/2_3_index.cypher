// Частина 2, крок 2б. Індекс по country, переписаний запит і примусовий USING INDEX.
// Запуск: ./demo.sh cy 2_3_index.cypher
CREATE INDEX user_country_idx IF NOT EXISTS FOR (u:User) ON (u.country);
CALL db.awaitIndexes();

// Переписаний запит: починаємо «з користувачів»
PROFILE
MATCH (follower:User {country: "DE"})
MATCH (follower)-[:FOLLOWS]->(:Celebrity {name: "Popular Account"})
RETURN count(follower);

// Примусово через індекс
PROFILE
MATCH (follower:User {country: "DE"})
USING INDEX follower:User(country)
MATCH (follower)-[:FOLLOWS]->(:Celebrity {name: "Popular Account"})
RETURN count(follower);
