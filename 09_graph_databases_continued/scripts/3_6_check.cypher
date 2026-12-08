// Частина 3, бонус. Що насправді сталося після помилки в 3_6_trigger_small_node.
// Запуск: ./demo.sh cy 3_6_check.cypher
// Ребро ЗАПИСАНЕ (транзакція встигла зафіксуватися), а лічильник — ні: клієнт отримав помилку
// на операцію, яка насправді пройшла.
MATCH (c:Celebrity {name: "Small Account"})
RETURN c.follower_count AS counter, COUNT{(c)<-[:FOLLOWS]-(:User)} AS real_followers;

CALL apoc.trigger.remove('update-follower-count') YIELD name RETURN name AS removed;
