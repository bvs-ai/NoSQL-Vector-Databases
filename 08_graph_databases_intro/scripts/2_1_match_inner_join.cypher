// Крок 2.1. MATCH = INNER JOIN, OPTIONAL MATCH = LEFT JOIN.
// Запуск: ./demo.sh cy 2_1_match_inner_join.cypher   (після 2_0_dataset)

// Пастка: Dave (40 років) нічого не дивився — і зникає з результату.
MATCH (p:Person)-[:WATCHED]->(m:Movie)
WHERE p.age > 28
RETURN p.name, count(m) AS watched_count
ORDER BY watched_count DESC;

// Правильно: Dave лишається з нулем.
MATCH (p:Person)
WHERE p.age > 28
OPTIONAL MATCH (p)-[:WATCHED]->(m:Movie)
RETURN p.name, count(m) AS watched_count
ORDER BY watched_count DESC;
