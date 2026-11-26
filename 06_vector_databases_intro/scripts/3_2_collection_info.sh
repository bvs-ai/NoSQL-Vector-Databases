# Крок 3.2. Те, що показує Dashboard, — через REST API Qdrant (порт 6333).
# Запуск: ./demo.sh step 3.2 — або виконати кожну команду curl у своєму терміналі.
# Список колекцій
curl -s http://localhost:6333/collections
# Опис колекції: points_count = 10, indexed_vectors_count = 0 (на 10 точках граф HNSW не будується),
# vectors: size 384, distance Cosine, payload_schema — індекси за topic і year
curl -s http://localhost:6333/collections/articles
# Одна точка: вектор не повертаємо, лише payload
curl -s -X POST http://localhost:6333/collections/articles/points/scroll -H 'Content-Type: application/json' -d '{"limit": 1, "with_payload": true, "with_vector": false}'
