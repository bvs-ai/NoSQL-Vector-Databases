// Крок 3.2. Змінна довжина шляху: *1..1, *1..2, *1..3 і * без межі.
// Запуск: ./demo.sh cy 3_2_depth.cypher
MATCH (alice:Person {name: "Alice"})-[:FRIENDS_WITH*1..1]->(p:Person)
RETURN 1 AS depth, collect(DISTINCT p.name) AS reachable;

MATCH (alice:Person {name: "Alice"})-[:FRIENDS_WITH*1..2]->(p:Person)
RETURN 2 AS depth, collect(DISTINCT p.name) AS reachable;

MATCH (alice:Person {name: "Alice"})-[:FRIENDS_WITH*1..3]->(p:Person)
RETURN 3 AS depth, collect(DISTINCT p.name) AS reachable;

// Антипатерн для продакшену: * без верхньої межі. Тут граф крихітний — працює миттєво.
MATCH (alice:Person {name: "Alice"})-[:FRIENDS_WITH*]->(p:Person)
RETURN "*" AS depth, collect(DISTINCT p.name) AS reachable;

// Рекомендації з кроку 3.1, але від людей на відстані до 3 кроків.
// Henry (3 кроки) теж дивився The Godfather — голосів за нього стає два.
// (З *1..2 результат не зміниться: Dave на відстані 2 нічого не дивився.)
MATCH (alice:Person {name: "Alice"})-[:FRIENDS_WITH*1..3]->(friend)-[:WATCHED]->(m:Movie)
WHERE NOT (alice)-[:WATCHED]->(m)
RETURN m.title, count(DISTINCT friend) AS recommended_by,
       collect(DISTINCT friend.name) AS by_whom
ORDER BY recommended_by DESC, m.title;

// «Можливо, ви знайомі»: друзі друзів, які ще НЕ є прямими друзями.
// *2 — рівно два кроки; WHERE NOT — виключення тих, з ким Alice вже дружить.
MATCH (alice:Person {name: "Alice"})-[:FRIENDS_WITH*2]->(fof)
WHERE NOT (alice)-[:FRIENDS_WITH]->(fof) AND fof <> alice
RETURN DISTINCT fof.name AS you_may_know;