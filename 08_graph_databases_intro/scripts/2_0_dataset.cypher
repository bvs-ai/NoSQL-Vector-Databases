// Крок 2.0. Навчальний граф: 6 людей, 4 фільми, дружба й перегляди.
// Запуск: ./demo.sh cy 2_0_dataset.cypher   (спершу очищає всю базу)
MATCH (n) DETACH DELETE n;

// Один CREATE: змінні вузлів видно до кінця запиту, тому зв'язки
// створюємо одразу, без MATCH.
CREATE
  (alice:Person {name: "Alice", age: 30, city: "Berlin"}),
  (bob:Person {name: "Bob", age: 28, city: "Hamburg"}),
  (carol:Person {name: "Carol", age: 35, city: "Berlin"}),
  (dave:Person {name: "Dave", age: 40, city: "Munich"}),
  (eva:Person {name: "Eva", age: 25, city: "Berlin"}),
  (henry:Person {name: "Henry", age: 45, city: "Munich"}),

  (inception:Movie {title: "Inception", year: 2010}),
  (matrix:Movie {title: "The Matrix", year: 1999}),
  (interstellar:Movie {title: "Interstellar", year: 2014}),
  (godfather:Movie {title: "The Godfather", year: 1972}),

  (alice)-[:FRIENDS_WITH]->(bob),
  (alice)-[:FRIENDS_WITH]->(eva),
  (alice)-[:FRIENDS_WITH]->(carol),
  (bob)-[:FRIENDS_WITH]->(dave),
  (dave)-[:FRIENDS_WITH]->(henry),

  (alice)-[:WATCHED {rating: 5}]->(inception),
  (alice)-[:WATCHED {rating: 4}]->(interstellar),
  (bob)-[:WATCHED {rating: 4}]->(inception),
  (bob)-[:WATCHED {rating: 5}]->(matrix),
  (carol)-[:WATCHED {rating: 5}]->(matrix),
  (carol)-[:WATCHED {rating: 5}]->(godfather),
  (eva)-[:WATCHED {rating: 3}]->(inception),
  (eva)-[:WATCHED {rating: 5}]->(interstellar),
  (henry)-[:WATCHED {rating: 5}]->(godfather);

// Перевірка: скільки чого вийшло (у Browser замість цього — MATCH (n) RETURN n).
MATCH (n) RETURN labels(n)[0] AS label, count(*) AS nodes ORDER BY label;
MATCH ()-[r]->() RETURN type(r) AS rel, count(*) AS rels ORDER BY rel;
