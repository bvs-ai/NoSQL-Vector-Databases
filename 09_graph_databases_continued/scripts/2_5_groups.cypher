// Частина 2, крок 2г. Лікування: проміжний вузол-агрегатор Group (країна).
// Запуск: ./demo.sh cy 2_5_groups.cypher
// Модель будується з нуля: інакше в базі залишаться старі Celebrity і прямі FOLLOWS від User.
CALL apoc.periodic.iterate('MATCH (n) RETURN n', 'DETACH DELETE n', {batchSize: 5000}) YIELD total RETURN total AS deleted;

CREATE (:Celebrity {name: "Popular Account", follower_count: 0});
CREATE (:Group {country: "DE"});
CREATE (:Group {country: "US"});

FOREACH (i IN range(1, 10000) |
  CREATE (u:User {id: "u" + i, country: CASE WHEN i % 3 = 0 THEN "DE" ELSE "US" END})
  FOREACH (_ IN CASE WHEN i % 3 = 0 THEN [1] ELSE [] END |
    MERGE (g:Group {country: "DE"})
    CREATE (u)-[:MEMBER_OF]->(g)
  )
  FOREACH (_ IN CASE WHEN i % 3 <> 0 THEN [1] ELSE [] END |
    MERGE (g:Group {country: "US"})
    CREATE (u)-[:MEMBER_OF]->(g)
  )
);

MATCH (g:Group), (c:Celebrity {name: "Popular Account"})
CREATE (g)-[:FOLLOWS]->(c);

// Ступінь вузлів після перебудови: Celebrity — лише 2 ребра
MATCH (n) WHERE n:Celebrity OR n:Group
RETURN labels(n)[0] AS label, coalesce(n.name, n.country) AS name, COUNT{(n)--()} AS degree
ORDER BY degree DESC;

PROFILE
MATCH (p:Group {country: "DE"})-[:FOLLOWS]->(:Celebrity {name: "Popular Account"})
MATCH (follower:User)-[:MEMBER_OF]->(p)
RETURN count(follower);
