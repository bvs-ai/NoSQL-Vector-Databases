# Крок 3.1. Qdrant: колекція, payload-індекси, завантаження точок.
import os
import uuid
import csv
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, PayloadSchemaType
from sentence_transformers import SentenceTransformer

# QDRANT_HOST=qdrant у контейнері vector-py; з хоста — localhost
client = QdrantClient(host=os.getenv("QDRANT_HOST", "localhost"), port=6333)
model = SentenceTransformer("all-MiniLM-L6-v2")

DIM = 384
COLLECTION = "articles"

# Пересоздаємо колекцію (recreate_collection у нових клієнтах застарів — delete + create)
if client.collection_exists(COLLECTION):
    client.delete_collection(COLLECTION)
client.create_collection(
    collection_name=COLLECTION,
    vectors_config=VectorParams(size=DIM, distance=Distance.COSINE),
)

# Створюємо payload-індекси ВІДРАЗУ — до завантаження даних
# Це аналог CREATE INDEX у SQL: прискорює фільтрацію за цими полями
client.create_payload_index(
    collection_name=COLLECTION,
    field_name="topic",
    field_schema=PayloadSchemaType.KEYWORD,  # рядки з точним збігом
)
client.create_payload_index(
    collection_name=COLLECTION,
    field_name="year",
    field_schema=PayloadSchemaType.INTEGER,  # числа з range-запитами
)
print("Payload-індекси створено")

# Завантажуємо дані з того самого CSV
rows = []
with open("articles.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

texts = [f"{r['title']}. {r['text']}" for r in rows]
embeddings = model.encode(texts, normalize_embeddings=True)

# Формуємо точки (points) — основна одиниця даних у Qdrant
points = [
    PointStruct(
        id=str(uuid.uuid4()),            # UUID як ID
        vector=emb.tolist(),
        payload={
            "original_id": row["id"],
            "title": row["title"],
            "topic": row["topic"],
            "year": int(row["year"]),
            "lang": row["lang"],
            "text": row["text"],
        },
    )
    for emb, row in zip(embeddings, rows)
]

client.upsert(collection_name=COLLECTION, points=points)

info = client.get_collection(COLLECTION)
print(f"Завантажено {info.points_count} точок у колекцію '{COLLECTION}'")
print()
print("Відкрийте http://localhost:6333/dashboard — колекція з'явилася!")
print("Те саме через REST API: ./demo.sh step 3.2")
