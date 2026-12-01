# Крок 3.3. Гібридний пошук у Qdrant: dense + sparse, RRF на сервері.
"""Кожен документ має dense-вектор (зміст) і sparse-вектор (слова).
Шукаємо за dense, за sparse і за обома разом (RRF). Потім те саме, але sparse з IDF.

Запуск:    ./demo.sh step 3.3
Очікуємо:  dense і RRF можуть поставити Kafka 3.6 першим — чому, пояснено в коді й README.
"""
import os
import zlib
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, VectorParams,
    SparseVectorParams, SparseVector, Modifier,
    PointStruct,
    Prefetch, FusionQuery, Fusion,
)
from sentence_transformers import SentenceTransformer

COLLECTION = "hybrid_demo"

corpus = [
    "Apache Kafka is a distributed event streaming platform.",
    "Kafka 3.6 release notes detail various improvements and fixes.",
    "The changelog for Apache Kafka 3.7 includes bug fixes and new features.",
    "Introduction to distributed messaging systems and Kafka basics.",
    "Kafka version 3.7 documentation provides detailed upgrade instructions.",
]

client = QdrantClient(host=os.getenv("QDRANT_HOST", "localhost"), port=6333)
model = SentenceTransformer("all-MiniLM-L6-v2")


# 1. Текст → вектори

def text_to_dense(text):
    """Зміст тексту: 384 числа від моделі."""
    return model.encode(text, normalize_embeddings=True).tolist()


def text_to_sparse(text):
    """Слова тексту: номер слова → вага. Заглушка: кожне слово має вагу 1.0."""
    words = {word.strip(".,") for word in text.lower().split()}
    # Номер слова — crc32, а не hash(): hash() у Python інший у кожному запуску
    word_ids = [zlib.crc32(word.encode()) % 30000 for word in words]
    return SparseVector(indices=word_ids, values=[1.0] * len(word_ids))


# 2. Колекція: три вектори в кожного документа.
#    sparse і sparse_idf зберігають ОДНАКОВІ вектори. Різниця одна: для sparse_idf Qdrant
#    множить вагу слова на IDF, тож рідкісне слово важить більше за часте.

if client.collection_exists(COLLECTION):
    client.delete_collection(COLLECTION)

client.create_collection(
    COLLECTION,
    vectors_config={
        "dense": VectorParams(size=384, distance=Distance.COSINE),
    },
    sparse_vectors_config={
        "sparse": SparseVectorParams(),
        "sparse_idf": SparseVectorParams(modifier=Modifier.IDF),
    },
)

# 3. Завантажуємо документи

points = []
for doc_id, text in enumerate(corpus):
    sparse = text_to_sparse(text)
    points.append(PointStruct(
        id=doc_id,
        vector={"dense": text_to_dense(text), "sparse": sparse, "sparse_idf": sparse},
        payload={"text": text},
    ))
client.upsert(COLLECTION, points=points)


# 4. Три види пошуку. sparse_name — яке поле брати: "sparse" чи "sparse_idf"

def dense_search(query):
    return client.query_points(COLLECTION, query=text_to_dense(query), using="dense", limit=3).points


def sparse_search(query, sparse_name):
    return client.query_points(COLLECTION, query=text_to_sparse(query), using=sparse_name, limit=3).points


def hybrid_search(query, sparse_name):
    return client.query_points(
        COLLECTION,
        prefetch=[                                                    # спочатку два окремі пошуки
            Prefetch(query=text_to_dense(query), using="dense", limit=5),
            Prefetch(query=text_to_sparse(query), using=sparse_name, limit=5),
        ],
        query=FusionQuery(fusion=Fusion.RRF),                         # потім Qdrant зливає їх через RRF
        limit=3,
    ).points


def show(title, found):
    print(f"\n{title}:")
    for point in found:
        print(f"  id={point.id} Score: {point.score:.4f} | {point.payload['text']}")


# 5. Дослід 1: sparse без IDF

query = "Kafka 3.7 replication improvements"
print(f"=== Запит: '{query}', sparse без IDF ===")
show("Тільки dense (cosine)", dense_search(query))
show("Тільки sparse (спільні слова)", sparse_search(query, "sparse"))
show("Гібрид (RRF)", hybrid_search(query, "sparse"))

# Чому Kafka 3.6 (id=1) угорі:
# - документа «Kafka 3.7 ... replication» тут немає (він був у кроці 3.1),
#   а «improvements» є лише в документі про 3.6;
# - у трьох документів по два спільні слова, тому sparse-скор однаковий: 2.0.
#   Порядок рівних випадковий, і RRF успадковує цю випадковість.
# Скори RRF інші, ніж у 3.2: Qdrant рахує 1/(2 + rank), rank від 0, тобто k=2, а не 60.

# 6. Дослід 2: sparse з IDF. «improvements», «3.7», «changelog» важать більше за «kafka»

for query in ["Kafka 3.7 replication improvements", "Kafka changelog version 3.7"]:
    print(f"\n=== Запит: '{query}', sparse з IDF ===")
    show("Тільки sparse", sparse_search(query, "sparse_idf"))
    show("Гібрид (RRF)", hybrid_search(query, "sparse_idf"))
