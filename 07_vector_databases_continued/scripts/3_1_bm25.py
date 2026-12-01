# Крок 3.1. BM25: лексичний пошук бачить точні слова і числа.
"""Корпус із 5 речень, запит із точним номером версії. Друкуємо топ-3, скори всіх документів
і токени запиту.

Запуск:    ./demo.sh step 3.1
Очікуємо:  документ про Kafka 3.7 перший з великим відривом; без спільних слів скор рівно 0.
"""
from rank_bm25 import BM25Okapi
import numpy as np

corpus = [
    "Transformer models use attention mechanisms to process sequences.",
    "Apache Kafka is a distributed event streaming platform.",
    "Vector databases store high-dimensional embeddings for similarity search.",
    "BM25 is a probabilistic ranking algorithm used in information retrieval.",
    "Kafka 3.7 introduced improvements to replication and partition assignment.",
]
query = "Kafka 3.7 replication improvements"


def tokenize(text):
    return text.lower().split()


# 1. Індекс: BM25 працює зі списками слів, а не з векторами
bm25 = BM25Okapi([tokenize(doc) for doc in corpus])

# 2. Скор кожного документа для запиту
scores = bm25.get_scores(tokenize(query))
best_first = np.argsort(scores)[::-1]     # номери документів від найкращого

print(f"Запит: '{query}'\n")
print("BM25 Rankings:")
for rank, doc_id in enumerate(best_first[:3], start=1):
    print(f"{rank}. [{scores[doc_id]:.3f}] {corpus[doc_id][:65]}...")

# 3. Документи без спільних слів отримують рівно 0
print("\nУсі BM25-скори:", [round(float(score), 3) for score in scores])

# 4. «3.7» і «3.6» для BM25 — просто різні токени
print("Токени запиту:", tokenize(query))
