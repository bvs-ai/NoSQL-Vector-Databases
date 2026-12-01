# Крок 3.4 (бонус). Той самий гібридний пошук, але майже все робить Qdrant.
"""BM25, IDF і RRF рахує сервер: замість sparse-вектора передаємо просто текст.
На клієнті лишається тільки dense-модель: Qdrant у Docker її не має (у Qdrant Cloud — має).

Запуск:    ./demo.sh step 3.4
Очікуємо:  для кожного запиту — топ-3 після RRF.
"""
import os
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, VectorParams,
    SparseVectorParams, Modifier,
    Document, PointStruct,
    Prefetch, FusionQuery, Fusion,
)
from sentence_transformers import SentenceTransformer

COLLECTION = "hybrid_server"

# cloud_inference=True: клієнт не рахує Document сам, а надсилає текст на сервер
client = QdrantClient(host=os.getenv("QDRANT_HOST", "localhost"), port=6333, cloud_inference=True)
model = SentenceTransformer("all-MiniLM-L6-v2")

corpus = [
    "Apache Kafka is a distributed event streaming platform.",
    "Kafka 3.6 release notes detail various improvements and fixes.",
    "The changelog for Apache Kafka 3.7 includes bug fixes and new features.",
    "Introduction to distributed messaging systems and Kafka basics.",
    "Kafka version 3.7 documentation provides detailed upgrade instructions.",
]


def dense(text):
    return model.encode(text, normalize_embeddings=True).tolist()


def sparse(text):
    """Текст замість вектора: токени, ваги BM25 та IDF рахує Qdrant."""
    return Document(text=text, model="qdrant/bm25")


def create_collection():
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    client.create_collection(
        COLLECTION,
        vectors_config={"dense": VectorParams(size=384, distance=Distance.COSINE)},
        sparse_vectors_config={"sparse": SparseVectorParams(modifier=Modifier.IDF)},
    )


def load(texts):
    client.upsert(COLLECTION, points=[
        PointStruct(
            id=doc_id,
            vector={"dense": dense(text), "sparse": sparse(text)},
            payload={"text": text},
        )
        for doc_id, text in enumerate(texts)
    ])


def hybrid_search(query, limit=3):
    return client.query_points(
        COLLECTION,
        prefetch=[
            Prefetch(query=dense(query), using="dense", limit=5),
            Prefetch(query=sparse(query), using="sparse", limit=5),
        ],
        query=FusionQuery(fusion=Fusion.RRF),
        limit=limit,
    ).points


create_collection()
load(corpus)

for query in [
    "Kafka 3.7 replication improvements",
    "Kafka changelog version 3.7",
]:
    print(f"\nЗапит: '{query}'")
    for point in hybrid_search(query):
        print(f"  id={point.id} Score: {point.score:.4f} | {point.payload['text']}")
