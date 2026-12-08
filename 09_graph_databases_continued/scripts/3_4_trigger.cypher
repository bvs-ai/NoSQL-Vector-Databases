// Частина 3, крок 4. Тригер APOC: при новому FOLLOWS — перерахувати follower_count.
// Запуск: ./demo.sh cy 3_4_trigger.cypher   (після 3_0)
// Класичний API тригерів: apoc.trigger.add, phase: "after".
CALL apoc.trigger.add(
  'update-follower-count',
  'UNWIND $createdRelationships AS r
   WITH r
   WHERE type(r) = "FOLLOWS"
   WITH endNode(r) AS celebrity
   MATCH (:User)-[:FOLLOWS]->(celebrity)
   WITH celebrity, count(*) AS cnt
   SET celebrity.follower_count = cnt',
  {phase: "after"}
);

// Поточний лічильник
MATCH (c:Celebrity {name: "Popular Account"})
RETURN c.follower_count;

// Новий підписник
CREATE (newUser:User {id: "u99999", country: "FR"})
WITH newUser
MATCH (c:Celebrity {name: "Popular Account"})
CREATE (newUser)-[:FOLLOWS]->(c);

// Лічильник оновився автоматично?
MATCH (c:Celebrity {name: "Popular Account"})
RETURN c.follower_count;

// Керування тригерами
CALL apoc.trigger.list() YIELD name, paused RETURN name, paused;
CALL apoc.trigger.pause('update-follower-count') YIELD name, paused RETURN name, paused;

// Поки тригер на паузі, лічильник розходиться з реальною кількістю ребер —
// той самий ризик денормалізації, про який ішлося в частині 2.
CREATE (u:User {id: "u99998", country: "FR"})
WITH u MATCH (c:Celebrity {name: "Popular Account"}) CREATE (u)-[:FOLLOWS]->(c);
MATCH (c:Celebrity {name: "Popular Account"})
RETURN c.follower_count AS counter, COUNT{(c)<-[:FOLLOWS]-(:User)} AS real_followers;

CALL apoc.trigger.resume('update-follower-count') YIELD name, paused RETURN name, paused;

// Прибрати тригер, щоб він не спрацьовував у частині 4
CALL apoc.trigger.remove('update-follower-count') YIELD name, installed RETURN name, installed;
