// Частина 4, кроки 1–2. GDS: проекція → PageRank (stream, write, stats) → видалення проекції.
// Запуск: ./demo.sh cy 4_1_pagerank.cypher
CALL gds.list()
YIELD name
RETURN name
LIMIT 5;

// Очистити старі дані (батчами — після частин 2–3 у базі ~10 000 вузлів)
CALL apoc.periodic.iterate('MATCH (n) RETURN n', 'DETACH DELETE n', {batchSize: 5000}) YIELD total RETURN total AS deleted;

CREATE
  (alice:Person {name: "Alice"}),
  (bob:Person {name: "Bob"}),
  (carol:Person {name: "Carol"}),
  (dave:Person {name: "Dave"}),
  (eve:Person {name: "Eve"}),
  (frank:Person {name: "Frank"}),
  (alice)-[:KNOWS]->(bob),
  (bob)-[:KNOWS]->(carol),
  (carol)-[:KNOWS]->(alice),
  (dave)-[:KNOWS]->(alice),
  (dave)-[:KNOWS]->(carol),
  (eve)-[:KNOWS]->(bob),
  (frank)-[:KNOWS]->(eve);

// Вхідні зв'язки кожного — щоб порівняти з PageRank
MATCH (p:Person)
RETURN p.name AS name, COUNT{(p)<-[:KNOWS]-()} AS in_degree, [(x)-[:KNOWS]->(p) | x.name] AS known_by
ORDER BY in_degree DESC, name;

// Крок 1: проекція — копія підграфа в пам'яті
CALL gds.graph.project('socialGraph', 'Person', 'KNOWS')
YIELD graphName, nodeCount, relationshipCount
RETURN graphName, nodeCount, relationshipCount;

// Крок 2: stream — результат прямо в запит, у базу нічого не пишеться
CALL gds.pageRank.stream('socialGraph')
YIELD nodeId, score
RETURN gds.util.asNode(nodeId).name AS name, round(score, 4) AS score
ORDER BY score DESC;

// Крок 3: write — записати результат властивістю вузла
CALL gds.pageRank.write('socialGraph', {writeProperty: 'pageRankScore'})
YIELD nodePropertiesWritten, ranIterations
RETURN nodePropertiesWritten, ranIterations;

MATCH (p:Person)
RETURN p.name, round(p.pageRankScore, 4) AS pageRankScore
ORDER BY pageRankScore DESC;

// Третій режим — stats: лише зведена статистика, без даних по вузлах
CALL gds.pageRank.stats('socialGraph')
YIELD ranIterations, didConverge, centralityDistribution
RETURN ranIterations, didConverge, round(centralityDistribution.min, 4) AS min, round(centralityDistribution.max, 4) AS max;

// Проекції, що зараз займають пам'ять
CALL gds.graph.list() YIELD graphName, memoryUsage RETURN graphName, memoryUsage;

CALL gds.graph.drop('socialGraph') YIELD graphName RETURN graphName AS dropped;
