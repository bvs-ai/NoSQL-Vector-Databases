// Частина 3, бонус. Тригер через актуальний API APOC 5: apoc.trigger.install.
// apoc.trigger.add/pause/resume/remove з 3_4 в APOC 5 позначені як deprecated.
// Нові процедури виконуються в базі system і першим аргументом приймають ім'я бази.
// Запуск: ./demo.sh sys 3_5_trigger_install.cypher
// Тригер застосовується не миттєво: APOC перечитує тригери раз на apoc.trigger.refresh мс
// (типово 60 000; у нашому docker-compose.yml — 2 000).
// Інкрементна версія: +1 замість повного перерахунку 10 000 ребер на кожну нову підписку.
CALL apoc.trigger.install(
  'neo4j',
  'follower-count-inc',
  'UNWIND $createdRelationships AS r
   WITH r WHERE type(r) = "FOLLOWS"
   WITH endNode(r) AS celebrity, count(*) AS added
   SET celebrity.follower_count = coalesce(celebrity.follower_count, 0) + added',
  {phase: "afterAsync"}
);

CALL apoc.trigger.show('neo4j') YIELD name, paused RETURN name, paused;
