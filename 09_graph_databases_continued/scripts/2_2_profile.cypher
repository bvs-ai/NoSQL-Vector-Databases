// Частина 2, крок 2а. PROFILE без індексу: скільки німецьких підписників у Popular Account?
// Запуск: ./demo.sh cy 2_2_profile.cypher   (у Browser план видно картинкою, тут — таблицею)
PROFILE
MATCH (:Celebrity {name: "Popular Account"})<-[:FOLLOWS]-(follower:User)
WHERE follower.country = "DE"
RETURN count(follower);
