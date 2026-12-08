// Частина 3, бонус. Тригер із 3_4 (phase: "after") на звичайному, не «щільному» вузлі.
// Запуск: ./demo.sh reset && ./demo.sh cy 3_6_trigger_small_node.cypher ; ./demo.sh cy 3_6_check.cypher
// Очікування: останній запит завершиться помилкою "Unable to complete transaction".
// Причина (debug.log): тригер у фазі after виконується в тому самому потоці, поки транзакція, що
// створила ребро, ще тримає exclusive lock на вузлі Celebrity → тригер не може взяти той самий lock.
// У 3_4 цього не видно: у вузла з >50 ребрами (dense node) при додаванні ребра блокується
// група ребер, а не сам вузол.
CREATE (c:Celebrity {name: "Small Account", follower_count: 0})
WITH c UNWIND range(1, 10) AS i
CREATE (:User {id: "s" + i})-[:FOLLOWS]->(c);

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
) YIELD name RETURN name;

CREATE (u:User {id: "s11"})
WITH u MATCH (c:Celebrity {name: "Small Account"})
CREATE (u)-[:FOLLOWS]->(c);
