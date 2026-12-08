// Частина 1, крок 1. Наївне перенесення реляційної схеми: таблиця → мітка, рядок → вузол,
// зовнішній ключ → ребро. OrderItem — окремий вузол, як окрема таблиця в SQL.
// Запуск: ./demo.sh cy 1_1_naive.cypher   (у Browser після CREATE виконайте MATCH (n) RETURN n)
MATCH (n) DETACH DELETE n;

CREATE
  (alice:User {id: "u1", name: "Alice", email: "alice@example.com"}),
  (laptop:Product {id: "p1", title: "Laptop Pro", price: 1299}),
  (electronics:Category {id: "c1", name: "Electronics"}),
  (order1:Order {id: "o1", created_at: "2024-01-15"}),
  (item1:OrderItem {id: "oi1", qty: 1, price: 1299})
CREATE
  (alice)-[:PLACED]->(order1),
  (order1)-[:CONTAINS]->(item1),
  (item1)-[:FOR]->(laptop),
  (laptop)-[:IN_CATEGORY]->(electronics);

// Текстовий замінник картинки з Browser: весь ланцюжок від Alice до категорії.
// Щоб дістатися від покупця до товару, треба пройти через OrderItem — зайвий «стрибок».
MATCH path = (:User {name: "Alice"})-[*]->(:Category)
RETURN [n IN nodes(path) | labels(n)[0]] AS chain, length(path) AS hops;
