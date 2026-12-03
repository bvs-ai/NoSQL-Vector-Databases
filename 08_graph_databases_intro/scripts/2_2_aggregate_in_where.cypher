// Крок 2.2. Агрегат у WHERE — помилка (у SQL тут був би HAVING).
// Запуск: ./demo.sh cy 2_2_aggregate_in_where.cypher
// Очікуємо помилку: Neo4j не дозволяє агрегатну функцію в WHERE.
MATCH (p:Person)-[:FRIENDS_WITH]->(friend:Person)
WHERE count(friend) > 2
RETURN p.name, count(friend) AS friend_count;
