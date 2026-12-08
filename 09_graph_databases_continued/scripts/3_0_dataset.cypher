// Частина 3, підготовка. Дані для APOC: знаменитість і 10 000 прямих підписників (як у 2_1).
// Запуск: ./demo.sh reset && ./demo.sh cy 3_0_dataset.cypher
// Після 2_5 прямих FOLLOWS від User уже немає; тригер із 3_4 тоді перерахував би лічильник як 1.
// Тому повертаємо пряму модель.
// Спершу очищаємо базу: інакше повторний запуск задвоїть знаменитість і підписників.
CALL apoc.periodic.iterate('MATCH (n) RETURN n', 'DETACH DELETE n', {batchSize: 5000}) YIELD total RETURN total AS deleted;
CREATE (:Celebrity {name: "Popular Account", follower_count: 0});
FOREACH (i IN range(1, 10000) |
  CREATE (:User {id: "u" + i, country: CASE WHEN i % 3 = 0 THEN "DE" ELSE "US" END})
);
MATCH (u:User), (c:Celebrity {name: "Popular Account"})
CREATE (u)-[:FOLLOWS]->(c);
MATCH (c:Celebrity) SET c.follower_count = COUNT{(c)<-[:FOLLOWS]-()} RETURN c.name, c.follower_count;
