# Крок 1.3. IVF: кластеризація простору і nprobe.
"""Ділимо простір на 300 кластерів, шукаємо лише в nprobe найближчих.
Що буде, якщо nprobe = nlist, тобто перевірити всі кластери?

Запуск:    ./demo.sh step 1.3
Очікуємо:  train() обов'язковий; recall росте з nprobe; при nprobe = nlist recall = 1.0,
           але час — не менший, ніж у перебору.
"""
import time
import faiss
import numpy as np
from common import random_vectors, recall, timed_search

dim = 128              # розмірність вектора
n_vectors = 100_000    # векторів у базі
top_k = 10             # скільки сусідів шукаємо
nlist = 300            # IVF: кількість кластерів

# 1. Дані
np.random.seed(42)
base_vectors = random_vectors(n_vectors, dim)
query_vectors = random_vectors(5, dim)

# 2. Еталон: точний перебір
flat = faiss.IndexFlatL2(dim)
flat.add(base_vectors)
exact_ids, _ = timed_search(flat, query_vectors, top_k)

# 3. Індекс IVF: спершу train, потім add
quantizer = faiss.IndexFlatL2(dim)    # шукає найближчі центроїди кластерів
ivf = faiss.IndexIVFFlat(quantizer, dim, nlist)
print("is_trained до train():", ivf.is_trained)

# База мала, тож передаємо її всю. На великій базі для train беруть випадкову вибірку.
start = time.perf_counter()
ivf.train(base_vectors)             # k-means: знаходить nlist центроїдів
train_seconds = time.perf_counter() - start
print(f"is_trained після train(): {ivf.is_trained}  (k-means за {train_seconds:.1f} с)")

ivf.add(base_vectors)               # кожен вектор кладеться у свій кластер

# 4. Пошук у 30 кластерах із 300
ivf.nprobe = 30
found_ids, _ = timed_search(ivf, query_vectors, top_k)
print(f"Recall@{top_k} (nprobe=30): {recall(found_ids, exact_ids):.3f}")

# 5. Змінюємо nprobe. Беремо 100 запитів, щоб час і recall були стабільні.
query_vectors = random_vectors(100, dim)
flat.search(query_vectors, top_k)       # розігрів, щоб перший замір не був завищений
exact_ids, flat_ms = timed_search(flat, query_vectors, top_k)
print(f"\n100 запитів. Точний перебір: {flat_ms:.2f} мс/запит")

for nprobe in [1, 10, 30, 100, 300]:
    ivf.nprobe = nprobe
    found_ids, ms = timed_search(ivf, query_vectors, top_k)
    share = nprobe / nlist
    print(f"  nprobe={nprobe:3d} ({share:5.1%} кластерів) → recall@10 = {recall(found_ids, exact_ids):.3f}   {ms:.2f} мс/запит")
