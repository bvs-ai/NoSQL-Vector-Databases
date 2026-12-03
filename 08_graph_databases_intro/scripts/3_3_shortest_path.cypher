// Крок 3.3. Найкоротший шлях: перебір усіх шляхів проти shortestPath.
// Запуск: ./demo.sh cy 3_3_shortest_path.cypher

// «Інтуїтивний» спосіб: знайти ВСІ шляхи, відсортувати, взяти перший.
MATCH (a:Person {name: "Alice"}), (b:Person {name: "Henry"})
MATCH path = (a)-[:FRIENDS_WITH*]->(b)
RETURN [n IN nodes(path) | n.name] AS chain, length(path) AS hops
ORDER BY hops
LIMIT 1;

// Правильно: shortestPath, без стрілки — обхід в обидва боки.
MATCH (a:Person {name: "Alice"}), (b:Person {name: "Henry"})
MATCH path = shortestPath((a)-[:FRIENDS_WITH*]-(b))
RETURN [n IN nodes(path) | n.name] AS chain, length(path) AS hops;

// Напрямок має значення: від Henry до Alice за стрілками шляху немає,
// а без напрямку — є.
MATCH (h:Person {name: "Henry"}), (a:Person {name: "Alice"})
OPTIONAL MATCH directed = shortestPath((h)-[:FRIENDS_WITH*]->(a))
WITH h, a, directed
OPTIONAL MATCH undirected = shortestPath((h)-[:FRIENDS_WITH*]-(a))
RETURN length(directed) AS directed_hops, length(undirected) AS undirected_hops;
