// Частина 2, крок 3. Денормалізований лічильник на вузлі.
// Запуск: ./demo.sh cy 2_6_counter.cypher   (після 2_5: підписники тепер ідуть через Group)
// Після 2_5 прямих ребер (:User)-[:FOLLOWS]->(c) немає, тому рахуємо через групи —
// результат той самий: 10 000.
MATCH (:User)-[:MEMBER_OF]->(:Group)-[:FOLLOWS]->(c:Celebrity {name: "Popular Account"})
WITH c, count(*) AS total
SET c.follower_count = total
RETURN c.follower_count;

// Тепер «скільки підписників» — одне читання властивості
PROFILE
MATCH (c:Celebrity {name: "Popular Account"})
RETURN c.follower_count;
