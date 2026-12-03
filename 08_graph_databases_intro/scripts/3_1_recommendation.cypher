// Крок 3.1. Рекомендації: «фільми друзів, яких Alice ще не бачила».
// Запуск: ./demo.sh cy 3_1_recommendation.cypher

// Наївний запит: третій MATCH — це ВИМОГА, а не виключення. Виходить перетин.
MATCH (alice:Person {name: "Alice"})-[:FRIENDS_WITH]->(friend:Person)
MATCH (friend)-[:WATCHED]->(m:Movie)
MATCH (alice)-[:WATCHED]->(m)
RETURN DISTINCT m.title;

// Правильно: патерн-предикат WHERE NOT — різниця.
MATCH (alice:Person {name: "Alice"})-[:FRIENDS_WITH]->(friend)-[:WATCHED]->(m:Movie)
WHERE NOT (alice)-[:WATCHED]->(m)
RETURN DISTINCT m.title, count(friend) AS recommended_by
ORDER BY recommended_by DESC;
