# Крок 1.4. IVF+PQ: стиснення пам'яті.
"""PQ ділить вектор на m частин і зберігає кожну одним байтом. Дивимося, скільки пам'яті
зекономили, скільки точності втратили і як на це впливає m.

Запуск:    ./demo.sh step 1.4          # ~40 с: п'ять навчань PQ на 4 ядрах
Очікуємо:  стиснення 48x за формулою, ~32x насправді; що більше m, то вищий recall і більший індекс.
"""
import faiss
import numpy as np
from common import random_vectors, recall, size_mb, timed_search

faiss.omp_set_num_threads(4)    # навчання PQ важке: не займаємо всі ядра комп'ютера

dim = 384              # розмірність вектора
n_vectors = 100_000    # векторів у базі
top_k = 5              # скільки сусідів шукаємо
nlist = 256            # IVF: кількість кластерів
pq_m = 32              # m у теорії PQ: на скільки частин (підвекторів) ділимо вектор
nbits = 8              # PQ: біт на частину (8 біт = 1 байт)

# 1. Дані
np.random.seed(42)
base_vectors = random_vectors(n_vectors, dim)
query_vectors = random_vectors(1, dim)

# 2. Еталон: точний перебір
flat = faiss.IndexFlatL2(dim)
flat.add(base_vectors)
exact_ids, _ = timed_search(flat, query_vectors, top_k)
print("Exact: ", exact_ids[0])

# 3. Індекс IVF+PQ
quantizer = faiss.IndexFlatL2(dim)
ivfpq = faiss.IndexIVFPQ(quantizer, dim, nlist, pq_m, nbits)
ivfpq.train(base_vectors)
ivfpq.add(base_vectors)
ivfpq.nprobe = 16                   # із nlist = 256 кластерів дивимося 16, тобто 6.25%
found_ids, _ = timed_search(ivfpq, query_vectors, top_k)
print("IVF+PQ:", found_ids[0])

# 4. Пам'ять за формулою
flat_bytes = n_vectors * dim * 4    # float32 = 4 байти
ivfpq_bytes = n_vectors * pq_m      # pq_m байт на вектор після стиснення
print(f"\nFlat  : {flat_bytes / 1e6:.1f} МБ")
print(f"IVF+PQ: {ivfpq_bytes / 1e6:.1f} МБ")
print(f"Стиснення: {flat_bytes // ivfpq_bytes}x")

# 5. Пам'ять насправді
flat_mb = size_mb(flat)
ivfpq_mb = size_mb(ivfpq)
print("\nСправжній розмір серіалізованого індексу:")
print(f"  Flat  : {flat_mb:.1f} МБ")
print(f"  IVF+PQ: {ivfpq_mb:.1f} МБ  (коди + id по 8 байт + центроїди + кодбуки)")
print(f"  Стиснення: {flat_mb / ivfpq_mb:.0f}x")

# 6. Точність на 100 запитах
query_vectors = random_vectors(100, dim)
exact_ids, _ = timed_search(flat, query_vectors, top_k)
found_ids, _ = timed_search(ivfpq, query_vectors, top_k)
print(f"\nrecall@{top_k} IVF+PQ на 100 запитах (nprobe=16): {recall(found_ids, exact_ids):.3f}")

# 7. Різні pq_m на тих самих даних: більше частин → точніше, але більше пам'яті
print(f"\nРізні m (100 запитів, nprobe=16, Flat = {flat_mb:.1f} МБ):")
for pq_m in [16, 32, 64, 96]:      # dim має ділитися на pq_m без остачі
    index = faiss.IndexIVFPQ(faiss.IndexFlatL2(dim), dim, nlist, pq_m, nbits)
    index.train(base_vectors)
    index.add(base_vectors)
    index.nprobe = 16              # із nlist = 256 кластерів дивимося 16, тобто 6.25%
    found_ids, _ = timed_search(index, query_vectors, top_k)
    print(f"  m={pq_m:2d}  шматок з {dim // pq_m:2d} чисел → 1 байт   {size_mb(index):5.1f} МБ   recall@{top_k} = {recall(found_ids, exact_ids):.3f}")
