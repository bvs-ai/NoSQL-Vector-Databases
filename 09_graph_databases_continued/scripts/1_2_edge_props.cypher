// Частина 1, крок 2. Правильна модель: OrderItem зникає, qty і unit_price — властивості ребра INCLUDES.
// Запуск: ./demo.sh cy 1_2_edge_props.cypher
MATCH (n) DETACH DELETE n;

CREATE
  (alice:User {id: "u1", name: "Alice", email: "alice@example.com"}),
  (bob:User {id: "u2", name: "Bob", email: "bob@example.com"}),
  (laptop:Product {id: "p1", title: "Laptop Pro", price: 1299}),
  (monitor:Product {id: "p2", title: "Monitor 4K", price: 499}),
  (headphones:Product {id: "p3", title: "Headphones", price: 199}),
  (electronics:Category {id: "c1", name: "Electronics"}),
  (order1:Order {id: "o1", created_at: "2024-01-15"}),
  (order2:Order {id: "o2", created_at: "2024-01-20"}),
  (order3:Order {id: "o3", created_at: "2024-01-22"})
CREATE
  (laptop)-[:IN_CATEGORY]->(electronics),
  (monitor)-[:IN_CATEGORY]->(electronics),
  (headphones)-[:IN_CATEGORY]->(electronics),
  (alice)-[:PLACED {at: "2024-01-15"}]->(order1),
  (alice)-[:PLACED {at: "2024-01-20"}]->(order2),
  (bob)-[:PLACED {at: "2024-01-22"}]->(order3),
  // qty і unit_price тепер властивості ребра — не окремий вузол
  (order1)-[:INCLUDES {qty: 1, unit_price: 1299}]->(laptop),
  (order1)-[:INCLUDES {qty: 2, unit_price: 499}]->(monitor),
  (order2)-[:INCLUDES {qty: 1, unit_price: 199}]->(headphones),
  (order3)-[:INCLUDES {qty: 1, unit_price: 1299}]->(laptop),
  (alice)-[:VIEWED]->(monitor),
  (alice)-[:VIEWED]->(headphones),
  (alice)-[:REVIEWED {rating: 5, text: "Чудовий ноутбук!"}]->(laptop),
  (bob)-[:REVIEWED {rating: 4, text: "Хороший монітор"}]->(monitor);

// Що купила Alice і на яку суму?
MATCH (u:User {name: "Alice"})-[:PLACED]->(:Order)-[i:INCLUDES]->(p:Product)
RETURN p.title, sum(i.qty * i.unit_price) AS total_spent
ORDER BY total_spent DESC;

// Крок 3, правило 3: ієрархія — другою міткою, а не окремим вузлом.
MATCH (alice:User {name: "Alice"}) SET alice:Premium;
MATCH (u:Premium) RETURN u.name, labels(u) AS labels;
