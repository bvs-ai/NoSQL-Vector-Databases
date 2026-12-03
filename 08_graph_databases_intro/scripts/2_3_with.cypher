// Крок 2.3. WITH — «труба» між етапами запиту.
// Запуск: ./demo.sh cy 2_3_with.cypher

// Фільтр по агрегату: WITH ... WHERE замість HAVING.
MATCH (p:Person)-[:FRIENDS_WITH]->(friend:Person)
WITH p, count(friend) AS friend_count
WHERE friend_count > 2
RETURN p.name, friend_count
ORDER BY friend_count DESC;

// Топ-2 за кількістю друзів, потім другий MATCH тільки для них.
MATCH (p:Person)-[:FRIENDS_WITH]->(friend:Person)
WITH p, count(friend) AS friend_count
ORDER BY friend_count DESC
LIMIT 2
MATCH (p)-[:WATCHED]->(m:Movie)
RETURN p.name, friend_count, collect(m.title) AS movies;

// Чому друге місце «випадкове»: у Bob і Dave по одному другу — нічия.
MATCH (p:Person)-[:FRIENDS_WITH]->(friend:Person)
RETURN p.name, count(friend) AS friend_count
ORDER BY friend_count DESC, p.name;



// Довгий конвеєр: MATCH → WITH → WHERE кілька разів поспіль.
// Порадити Alice фільми, які високо оцінили друзі з її міста, яких вона не бачила
// і які дивилися хоча б двоє.

// Етап 1: друзі Alice з її міста
MATCH (me:Person {name: "Alice"})-[:FRIENDS_WITH]-(f:Person)
WHERE f.city = me.city                                  // WHERE при MATCH фільтрує патерн
WITH me, f                                              // → Eva, Carol (обидві з Berlin)
// Етап 2: що вони дивилися, середня оцінка по фільму
MATCH (f)-[w:WATCHED]->(m:Movie)
WITH me, m, count(f) AS friends, avg(w.rating) AS avg_rating   // групування по me, m
WHERE avg_rating >= 4                                   // WHERE при WITH — фільтр по агрегату, як HAVING
  AND NOT (me)-[:WATCHED]->(m)                          // Alice ще не дивилась → The Matrix, The Godfather
// Етап 3: скільки всього людей дивилися ці фільми
MATCH (viewer:Person)-[:WATCHED]->(m)
WITH m, friends, avg_rating, count(viewer) AS viewers   // me не передали — далі його немає
WHERE viewers >= 2

RETURN m.title AS movie, friends, avg_rating, viewers
ORDER BY viewers DESC, movie;

// Після WITH змінної friend уже немає — цей запит впаде з помилкою
// «Variable `friend` not defined». Він останній у файлі навмисно.
MATCH (p:Person)-[:FRIENDS_WITH]->(friend:Person)
WITH p, count(friend) AS friend_count
RETURN p.name, friend.name;
