// Частина 2, крок 1. Знаменитість і 10 000 підписників — супер-вузол.
// Запуск: ./demo.sh cy 2_1_supernode.cypher   (після частини 1, без очищення)
CREATE (:Celebrity {name: "Popular Account", follower_count: 0});

// 10 000 користувачів: кожен третій — DE, решта — US
FOREACH (i IN range(1, 10000) |
  CREATE (:User {id: "u" + i, country: CASE WHEN i % 3 = 0 THEN "DE" ELSE "US" END})
);

// Зв'язати всіх User зі знаменитістю (Alice і Bob з частини 1 теж User — їх теж зачепить)
MATCH (u:User), (c:Celebrity {name: "Popular Account"})
CREATE (u)-[:FOLLOWS]->(c);

// Пошук супер-вузлів за ступенем
MATCH (n)
WITH n, COUNT{(n)--()} AS degree
WHERE degree > 1000
RETURN labels(n), n.name, degree
ORDER BY degree DESC;
