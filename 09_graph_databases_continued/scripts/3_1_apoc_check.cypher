// Частина 3, крок 1. APOC підключено? apoc.meta.stats — статистика бази одним викликом.
// Запуск: ./demo.sh cy 3_1_apoc_check.cypher
CALL apoc.meta.stats()
YIELD labels, relTypesCount
RETURN labels, relTypesCount;
