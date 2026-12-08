// Частина 3, крок 3. apoc.load.json: дані із зовнішнього API прямо з Cypher (потрібен інтернет).
// Запуск: ./demo.sh cy 3_3_load_json.cypher
CALL apoc.load.json('https://jsonplaceholder.typicode.com/users')
YIELD value
RETURN value.id, value.name, value.email
LIMIT 5;

CALL apoc.load.json('https://jsonplaceholder.typicode.com/users')
YIELD value
MERGE (u:ExternalUser {id: value.id})
SET u.name = value.name,
    u.email = value.email,
    u.city = value.address.city
RETURN count(u) AS imported;

MATCH (u:ExternalUser)
RETURN u.name, u.city
LIMIT 5;
