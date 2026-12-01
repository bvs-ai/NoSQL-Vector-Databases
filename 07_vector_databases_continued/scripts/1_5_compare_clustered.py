# Крок 1.5. (бонус) HNSW, IVF, IVF+PQ на даних, схожих на ембединги: recall, час, пам'ять.
"""У кроках 1.2–1.4 вектори випадкові, тому всі точки майже однаково далекі
одна від одної і recall низький. Справжні ембединги — хмарки навколо тем: 200 центрів «тем» + шум.
Тут на таких хмарках порівнюємо всі індекси й додаємо re-ranking.
Recall IVF+PQ інший, ніж у 1.4: інші дані, тут recall@10 (там recall@5), nlist і nprobe теж інші.

Запуск:    ./demo.sh step 1.5
Очікуємо:  HNSW і IVF дають recall ~0.9–1.0 за частки мілісекунди; IVF+PQ стискає в ~30 разів,
           але recall@10 низький; більше частин (pq_m) і re-ranking по оригіналах його повертають.
"""
import faiss
import numpy as np
from common import normalize, recall, size_mb, timed_search

dim = 384              # розмірність вектора
n_vectors = 100_000    # векторів у базі
n_queries = 200        # запитів
top_k = 10             # скільки сусідів шукаємо
n_topics = 200         # «тем», навколо яких лежать вектори
nlist = 316            # IVF: кількість кластерів ≈ sqrt(100 000)

# 1. Дані: вектор = центр випадкової теми + шум
rng = np.random.default_rng(7)
topic_centers = rng.standard_normal((n_topics, dim)).astype(np.float32)


def vectors_around_topics(count):
    topics = rng.integers(0, n_topics, count)
    noise = rng.standard_normal((count, dim)).astype(np.float32)
    return normalize(topic_centers[topics] + noise)


base_vectors = vectors_around_topics(n_vectors)
query_vectors = vectors_around_topics(n_queries)


def print_row(name, recall_value, ms, index):
    print(f"{name:<32} recall@10 = {recall_value:.3f}   {ms:6.3f} мс/запит   {size_mb(index):7.1f} МБ")


def measure(name, index):
    found_ids, ms = timed_search(index, query_vectors, top_k)
    print_row(name, recall(found_ids, exact_ids), ms, index)


def new_ivfpq(pq_m):
    return faiss.IndexIVFPQ(faiss.IndexFlatL2(dim), dim, nlist, pq_m, 8)


# 2. Flat: точний перебір, еталон для решти
flat = faiss.IndexFlatL2(dim)
flat.add(base_vectors)
exact_ids, flat_ms = timed_search(flat, query_vectors, top_k)
print_row("Flat (точний перебір)", 1.0, flat_ms, flat)

# 3. HNSW
hnsw = faiss.IndexHNSWFlat(dim, 32)
hnsw.hnsw.efConstruction = 64
hnsw.add(base_vectors)
for ef_search in [16, 64]:
    hnsw.hnsw.efSearch = ef_search
    measure(f"HNSW M=32 efSearch={ef_search}", hnsw)

# 4. IVF
ivf = faiss.IndexIVFFlat(faiss.IndexFlatL2(dim), dim, nlist)
ivf.train(base_vectors)
ivf.add(base_vectors)
for nprobe in [1, 10]:
    ivf.nprobe = nprobe
    measure(f"IVF nlist={nlist} nprobe={nprobe}", ivf)

# 5. IVF+PQ: 32 байти на вектор
pq32 = new_ivfpq(pq_m=32)
pq32.train(base_vectors)
pq32.add(base_vectors)
for nprobe in [1, 10]:
    pq32.nprobe = nprobe
    measure(f"IVF+PQ m=32 nprobe={nprobe}", pq32)

# 6. IVF+PQ: 96 байтів на вектор — точніше, але більше пам'яті
pq96 = new_ivfpq(pq_m=96)
pq96.train(base_vectors)
pq96.add(base_vectors)
pq96.nprobe = 10
measure("IVF+PQ m=96 nprobe=10", pq96)

# 7. Re-ranking: PQ відбирає 100 кандидатів, точна відстань по оригіналах обирає з них топ-10
pq_candidates = new_ivfpq(pq_m=32)
pq_candidates.train(base_vectors)
pq_candidates.nprobe = 10
rerank = faiss.IndexRefineFlat(pq_candidates)
rerank.add(base_vectors)       # зберігає і стиснені коди, і оригінали
rerank.k_factor = 10           # кандидатів у 10 разів більше, ніж top_k
measure("IVF+PQ m=32 + rerank x10", rerank)
print("  (розмір rerank включає оригінальні вектори; у продакшні вони на диску)")
