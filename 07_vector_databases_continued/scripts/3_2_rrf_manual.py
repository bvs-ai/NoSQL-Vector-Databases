# Крок 3.2. RRF вручну: векторний пошук + BM25 → один рейтинг.
"""Топ-3 кожного методу, об'єднання через RRF, розклад RRF-скору для кожного документа
і порівняння зі зваженою сумою сирих скорів.

Запуск:    ./demo.sh step 3.2
Очікуємо:  вектори ставлять Kafka 3.6 вище за документацію 3.7; RRF піднімає обидва документи про 3.7.
"""
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

corpus = [
    "Apache Kafka is a distributed event streaming platform.",
    "Kafka 3.6 release notes detail various improvements and fixes.",
    "The changelog for Apache Kafka 3.7 includes bug fixes and new features.",
    "Introduction to distributed messaging systems and Kafka basics.",
    "Kafka version 3.7 documentation provides detailed upgrade instructions.",
]
query = "Kafka changelog version 3.7"


def tokenize(text):
    return text.lower().split()


def rank_docs(scores):
    """Номери документів від найкращого скору до найгіршого."""
    return [int(doc_id) for doc_id in np.argsort(scores)[::-1]]


def reciprocal_rank_fusion(rankings, rrf_k=60):
    """Скор документа = сума 1 / (rrf_k + місце) за всіма рейтингами. Самі скори не потрібні."""
    rrf_scores = {}
    for ranking in rankings:
        for place, doc_id in enumerate(ranking, start=1):
            rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + 1 / (rrf_k + place)
    return sorted(rrf_scores.items(), key=lambda item: item[1], reverse=True)

print(f"Запит: '{query}'\n")

# 1. Векторний пошук
model = SentenceTransformer("all-MiniLM-L6-v2")
doc_vectors = model.encode(corpus, normalize_embeddings=True)
query_vector = model.encode([query], normalize_embeddings=True)[0]
vector_scores = doc_vectors @ query_vector      # косинус запиту з кожним документом
print (f"Vector Scores: {vector_scores}")
vector_ranking = rank_docs(vector_scores)

# 2. BM25
bm25 = BM25Okapi([tokenize(doc) for doc in corpus])
bm25_scores = bm25.get_scores(tokenize(query))
print(f"BM25 Scores: {bm25_scores}\n")
bm25_ranking = rank_docs(bm25_scores)

# 3. Об'єднуємо два рейтинги
fused = reciprocal_rank_fusion([vector_ranking, bm25_ranking])

print("=== Тільки векторний пошук ===")
for doc_id in vector_ranking[:3]:
    print(f"  [{vector_scores[doc_id]:.3f}] {corpus[doc_id][:65]}...")

print("\n=== Тільки BM25 ===")
for doc_id in bm25_ranking[:3]:
    print(f"  [{bm25_scores[doc_id]:.3f}] {corpus[doc_id][:65]}...")

print("\n=== Гібридний RRF ===")
for doc_id, score in fused[:3]:
    print(f"  [RRF={score:.4f}] {corpus[doc_id][:65]}...")

# 4. Як складається RRF-скор: місця в обох списках
print("\nРозклад RRF (k=60): doc | ранг vec | ранг bm25 | 1/(60+r) + 1/(60+r)")
for doc_id, score in fused:
    vector_place = vector_ranking.index(doc_id) + 1
    bm25_place = bm25_ranking.index(doc_id) + 1
    formula = f"1/{60 + vector_place} + 1/{60 + bm25_place}"
    print(f"  doc{doc_id} | {vector_place} | {bm25_place} | {formula} = {score:.4f}   {corpus[doc_id][:40]}")

# 5. Чому не зважена сума: шкали різні
print(f"\nДіапазони скорів: cosine {vector_scores.min():.2f}…{vector_scores.max():.2f}, "
      f"BM25 {bm25_scores.min():.2f}…{bm25_scores.max():.2f}")

weighted = 0.5 * vector_scores + 0.5 * bm25_scores
print("Зважена сума 0.5*vec + 0.5*bm25 без нормалізації — топ-3:")
for doc_id in rank_docs(weighted)[:3]:
    parts = f"vec {vector_scores[doc_id]:.3f}, bm25 {bm25_scores[doc_id]:.3f}"
    print(f"  [{weighted[doc_id]:.3f}] ({parts}) {corpus[doc_id][:50]}")
