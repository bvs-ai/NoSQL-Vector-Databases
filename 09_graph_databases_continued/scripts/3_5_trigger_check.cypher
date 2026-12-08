// Частина 3, бонус. Перевірка тригера з 3_5_trigger_install (у базі neo4j).
// Запуск: ./demo.sh cy 3_5_trigger_check.cypher   (через кілька секунд після install — див. apoc.trigger.refresh)
MATCH (c:Celebrity {name: "Popular Account"}) RETURN c.follower_count AS before;
CREATE (u:User {id: "u99997", country: "FR"})
WITH u MATCH (c:Celebrity {name: "Popular Account"}) CREATE (u)-[:FOLLOWS]->(c);
CALL apoc.util.sleep(1000);
MATCH (c:Celebrity {name: "Popular Account"})
RETURN c.follower_count AS after, COUNT{(c)<-[:FOLLOWS]-(:User)} AS real_followers;
