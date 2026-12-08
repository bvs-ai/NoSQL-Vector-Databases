// Частина 3, крок 2. Масове оновлення: один великий SET проти apoc.periodic.iterate.
// Запуск: ./demo.sh cy 3_2_batch_update.cypher

// НЕБЕЗПЕЧНО на великому обсязі: одна транзакція, усі зміни в пам'яті до commit
MATCH (u:User)
SET u.score = 0;

// Правильно: батчі по 1000, кожен — окрема транзакція.
// Увага: після попереднього SET у всіх уже є score, тож умова IS NULL не знайде нікого.
CALL apoc.periodic.iterate(
  'MATCH (u:User) WHERE u.score IS NULL RETURN u',
  'SET u.score = 0',
  {batchSize: 1000, parallel: false}
)
YIELD batches, total, errorMessages
RETURN batches, total, errorMessages;

// Те саме на «чистому» полі — тепер видно 10 батчів по 1000
CALL apoc.periodic.iterate(
  'MATCH (u:User) WHERE u.level IS NULL RETURN u',
  'SET u.level = 1',
  {batchSize: 1000, parallel: false}
)
YIELD batches, total, timeTaken, committedOperations, failedOperations, errorMessages
RETURN batches, total, timeTaken, committedOperations, failedOperations, errorMessages;

// Бонус: те саме без APOC — вбудований Cypher, CALL { } IN TRANSACTIONS (Neo4j 4.4+).
// Працює лише в auto-commit транзакції: cypher-shell без :begin — так і є;
// у Neo4j Browser запит треба почати з :auto, у драйвері — session.run, а не executeWrite.
// Синтаксис WITH u усередині — для 5.18; у новіших 5.x можна CALL (u) { ... }.
MATCH (u:User) WHERE u.tier IS NULL
CALL {
  WITH u
  SET u.tier = "basic"
} IN TRANSACTIONS OF 1000 ROWS;

MATCH (u:User)
RETURN count(u) AS users, count(u.tier) AS with_tier;
