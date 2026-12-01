# Крок 1.2. HNSW: як efSearch впливає на recall і час.
"""Будуємо граф один раз, потім шукаємо з різним efSearch і порівнюємо з точним перебором.

Запуск:    ./demo.sh step 1.2          # 5 запитів
           ./demo.sh step 1.2 200      # 200 запитів — стабільніший recall
Очікуємо:  recall росте зі збільшенням efSearch, приріст спадає.
"""
import sys
import time
import faiss
import numpy as np
from common import random_vectors, recall, timed_search

dim = 128              # розмірність вектора
n_vectors = 100_000    # векторів у базі
top_k = 10             # скільки сусідів шукаємо
hnsw_M = 32            # M у теорії HNSW: ребер на вершину (на нижньому рівні до 2M)

n_queries = 5
if len(sys.argv) > 1:
    n_queries = int(sys.argv[1])

# 1. Дані
np.random.seed(42)
base_vectors = random_vectors(n_vectors, dim)
query_vectors = random_vectors(n_queries, dim)

# 2. Еталон: точний перебір
flat = faiss.IndexFlatL2(dim)
flat.add(base_vectors)
exact_ids, _ = timed_search(flat, query_vectors, top_k)

# 3. Граф HNSW
hnsw = faiss.IndexHNSWFlat(dim, hnsw_M)
hnsw.hnsw.efConstruction = 64    # якість побудови графа — задається ДО add
start = time.perf_counter()
hnsw.add(base_vectors)           # граф будується тут
build_seconds = time.perf_counter() - start
print(f"Граф HNSW на {n_vectors:,} векторів побудовано за {build_seconds:.1f} с; запитів: {n_queries}\n")

# 4. Той самий граф, різний efSearch
for ef_search in [16, 32, 64, 128, 256, 512]:
    hnsw.hnsw.efSearch = ef_search      # змінюється будь-коли, без перебудови
    found_ids, ms = timed_search(hnsw, query_vectors, top_k)
    print(f"efSearch={ef_search:4d} → recall@10 = {recall(found_ids, exact_ids):.3f}   ({ms:.2f} мс/запит)")
