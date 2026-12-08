// Частина 4, крок 3. Dijkstra: найкоротший шлях з урахуванням ваги ребер (distance).
// Запуск: ./demo.sh cy 4_2_dijkstra.cypher
MATCH (n) DETACH DELETE n;

CREATE
  (berlin:City {name: "Berlin", lat: 52.52, lon: 13.40}),
  (hamburg:City {name: "Hamburg", lat: 53.55, lon: 9.99}),
  (frankfurt:City {name: "Frankfurt", lat: 50.11, lon: 8.68}),
  (cologne:City {name: "Cologne", lat: 50.93, lon: 6.96}),
  (paris:City {name: "Paris", lat: 48.85, lon: 2.35}),
  (berlin)-[:ROAD {distance: 300}]->(hamburg),
  (berlin)-[:ROAD {distance: 550}]->(frankfurt),
  (frankfurt)-[:ROAD {distance: 200}]->(cologne),
  (cologne)-[:ROAD {distance: 500}]->(paris),
  (frankfurt)-[:ROAD {distance: 600}]->(paris);

// Проекція з вагами
CALL gds.graph.project('roads', 'City', {ROAD: {properties: 'distance'}})
YIELD graphName, nodeCount, relationshipCount
RETURN graphName, nodeCount, relationshipCount;

// Найкоротший шлях Berlin → Paris за відстанню
MATCH (source:City {name: "Berlin"}), (target:City {name: "Paris"})
CALL gds.shortestPath.dijkstra.stream('roads', {
  sourceNode: id(source),
  targetNode: id(target),
  relationshipWeightProperty: 'distance'
})
YIELD nodeIds, totalCost
RETURN
  totalCost AS km,
  [nodeId IN nodeIds | gds.util.asNode(nodeId).name] AS route;

// Для порівняння — Cypher shortestPath: мінімум ребер, відстань ігнорується
MATCH p = shortestPath((:City {name: "Berlin"})-[:ROAD*]->(:City {name: "Paris"}))
RETURN [c IN nodes(p) | c.name] AS route, length(p) AS hops,
       reduce(km = 0, r IN relationships(p) | km + r.distance) AS km;

CALL gds.graph.drop('roads') YIELD graphName RETURN graphName AS dropped;

// Додамо пряму дорогу Berlin → Paris 900 км.
// Проекція — знімок даних: після зміни графа її треба створити заново.
MATCH (b:City {name: "Berlin"}), (p:City {name: "Paris"})
CREATE (b)-[:ROAD {distance: 900}]->(p);

CALL gds.graph.project('roads', 'City', {ROAD: {properties: 'distance'}})
YIELD graphName, relationshipCount
RETURN graphName, relationshipCount;

MATCH (source:City {name: "Berlin"}), (target:City {name: "Paris"})
CALL gds.shortestPath.dijkstra.stream('roads', {
  sourceNode: source,
  targetNode: target,
  relationshipWeightProperty: 'distance'
})
YIELD nodeIds, totalCost
RETURN totalCost AS km, [nodeId IN nodeIds | gds.util.asNode(nodeId).name] AS route;

CALL gds.graph.drop('roads') YIELD graphName RETURN graphName AS dropped;

// Коли «менше ребер» і «менше кілометрів» розходяться: пряма дорога стала 1500 км.
MATCH (:City {name: "Berlin"})-[r:ROAD]->(:City {name: "Paris"}) SET r.distance = 1500;

MATCH p = shortestPath((:City {name: "Berlin"})-[:ROAD*]->(:City {name: "Paris"}))
RETURN "Cypher shortestPath" AS method, [c IN nodes(p) | c.name] AS route,
       reduce(km = 0, r IN relationships(p) | km + r.distance) AS km;

CALL gds.graph.project('roads', 'City', {ROAD: {properties: 'distance'}}) YIELD graphName RETURN graphName;

MATCH (source:City {name: "Berlin"}), (target:City {name: "Paris"})
CALL gds.shortestPath.dijkstra.stream('roads', {
  sourceNode: source, targetNode: target, relationshipWeightProperty: 'distance'
})
YIELD nodeIds, totalCost
RETURN "GDS Dijkstra" AS method, [nodeId IN nodeIds | gds.util.asNode(nodeId).name] AS route, totalCost AS km;

CALL gds.graph.drop('roads') YIELD graphName RETURN graphName AS dropped;
