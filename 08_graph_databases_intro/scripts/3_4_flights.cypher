// Крок 3.4 (бонус). Найкоротший шлях, коли маршрутів багато: shortestPath,
// allShortestPaths, найдешевший шлях і напрямок.
// Запуск: ./demo.sh cy 3_4_flights.cypher   (або ./demo.sh step 3.4)
//
// Окремий граф — авіарейси з Варшави до Лісабона: у друзів з 2_0 між Alice і Henry
// лише один шлях (крок 3_3), тут маршрутів п'ять. Мітка :Airport не
// перетинається з :Person, тож решта кроків не зачеплені.
//   WAW Варшава · FRA Франкфурт · MUC Мюнхен · VIE Відень · MAD Мадрид
//   BUD Будапешт · BGY Бергамо · BCN Барселона · LIS Лісабон
MATCH (a:Airport) DETACH DELETE a;

CREATE
  (waw:Airport {code: "WAW"}), (fra:Airport {code: "FRA"}), (muc:Airport {code: "MUC"}),
  (vie:Airport {code: "VIE"}), (mad:Airport {code: "MAD"}), (bud:Airport {code: "BUD"}),
  (bgy:Airport {code: "BGY"}), (bcn:Airport {code: "BCN"}), (lis:Airport {code: "LIS"}),

  (waw)-[:FLIGHT {price: 120}]->(fra), (fra)-[:FLIGHT {price: 180}]->(lis),
  (waw)-[:FLIGHT {price: 110}]->(muc), (muc)-[:FLIGHT {price: 170}]->(lis),
  (fra)-[:FLIGHT {price: 90}]->(mad),
  (waw)-[:FLIGHT {price: 60}]->(vie),  (vie)-[:FLIGHT {price: 70}]->(mad),
  (mad)-[:FLIGHT {price: 40}]->(lis),
  (waw)-[:FLIGHT {price: 25}]->(bud),  (bud)-[:FLIGHT {price: 30}]->(bgy),
  (bgy)-[:FLIGHT {price: 35}]->(bcn),  (bcn)-[:FLIGHT {price: 30}]->(lis);

// 1. Усі маршрути. reduce підсумовує ціну по зв'язках шляху (як fold/reduce у Java Stream).
MATCH path = (:Airport {code: "WAW"})-[:FLIGHT*]->(:Airport {code: "LIS"})
RETURN [a IN nodes(path) | a.code] AS route, length(path) AS hops,
       reduce(total = 0, f IN relationships(path) | total + f.price) AS price
ORDER BY hops, price;

// 2. «Інтуїтивний» спосіб: усі шляхи, сортування, перший. Працює, але спершу
// перелічує ВСІ маршрути, а потім викидає всі, крім одного.
MATCH path = (:Airport {code: "WAW"})-[:FLIGHT*]->(:Airport {code: "LIS"})
RETURN [a IN nodes(path) | a.code] AS route, length(path) AS hops
ORDER BY hops
LIMIT 1;

// 3. Правильно: shortestPath — пошук у ширину, зупиняється на першому знайденому.
// Маршрутів з 2 перельотами два, а повертається один — який саме, не гарантовано.
MATCH (from:Airport {code: "WAW"}), (to:Airport {code: "LIS"})
MATCH path = shortestPath((from)-[:FLIGHT*]->(to))
RETURN [a IN nodes(path) | a.code] AS route, length(path) AS hops;

// 4. allShortestPaths — усі шляхи мінімальної довжини.
MATCH (from:Airport {code: "WAW"}), (to:Airport {code: "LIS"})
MATCH path = allShortestPaths((from)-[:FLIGHT*]->(to))
RETURN [a IN nodes(path) | a.code] AS route, length(path) AS hops;

// 5. «Найкоротший» = найменше перельотів, ціну shortestPath не бачить.
// Найдешевший маршрут шукаємо перебором з reduce; на великому графі для цього
// потрібен алгоритм Дейкстри (тема 9, бібліотека GDS).
MATCH path = (:Airport {code: "WAW"})-[:FLIGHT*]->(:Airport {code: "LIS"})
WITH path, reduce(total = 0, f IN relationships(path) | total + f.price) AS price
RETURN [a IN nodes(path) | a.code] AS cheapest_route, length(path) AS hops, price
ORDER BY price
LIMIT 1;

// 6. Напрямок має значення: рейсів з Лісабона назад у графі немає.
// Без стрілки Neo4j «летить» по рейсах задом наперед — шлях знайдено, але він безглуздий.
// Без напрямку можна обходити лише симетричні зв'язки (дружба, сусідство).
MATCH (from:Airport {code: "LIS"}), (to:Airport {code: "WAW"})
OPTIONAL MATCH directed = shortestPath((from)-[:FLIGHT*]->(to))
WITH from, to, directed
OPTIONAL MATCH undirected = shortestPath((from)-[:FLIGHT*]-(to))
RETURN length(directed) AS directed_hops,
       [a IN nodes(undirected) | a.code] AS undirected_route;
