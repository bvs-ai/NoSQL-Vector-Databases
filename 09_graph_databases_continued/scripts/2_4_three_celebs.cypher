// Частина 2, крок 2в. Ще дві знаменитості з тими самими підписниками — чи передумає планувальник?
// Запуск: ./demo.sh cy 2_4_three_celebs.cypher
CREATE (:Celebrity {name: "Popular Account 2", follower_count: 0});
CREATE (:Celebrity {name: "Popular Account 3", follower_count: 0});

MATCH (u:User), (c:Celebrity)
WHERE c.name IN ["Popular Account 2", "Popular Account 3"]
CREATE (u)-[:FOLLOWS]->(c);

PROFILE
MATCH (:Celebrity)<-[:FOLLOWS]-(follower:User)
WHERE follower.country = "DE"
RETURN count(follower);

// Контрольний запуск: ПЕРШИЙ запит (з фільтром за ім'ям) після появи трьох знаменитостей.
// Якщо план знову починається з Celebrity — планувальник «передумав» не через статистику,
// а тому, що попередній запит був іншим: без фільтра за name вузол Celebrity перестав бути
// вибірковою точкою входу.
PROFILE
MATCH (:Celebrity {name: "Popular Account"})<-[:FOLLOWS]-(follower:User)
WHERE follower.country = "DE"
RETURN count(follower);
