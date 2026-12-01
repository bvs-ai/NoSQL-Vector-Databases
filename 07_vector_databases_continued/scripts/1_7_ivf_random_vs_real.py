# Крок 1.7. (бонус) Той самий IVF: випадкові вектори проти справжніх ембедингів.
"""Усе однакове (розмір бази, dim, nlist, 200 запитів), різні лише дані. Порівнюємо recall@10 за однакового
nprobe і рахуємо, у скількох кошиках лежать справжні 10 сусідів.

Запуск:    ./demo.sh step 1.7     (ембединги спільні з кроком 1.6)
Очікуємо:  на справжніх даних той самий recall досягається за значно меншого nprobe.
"""
import faiss
import numpy as np
from common import normalize, recall, timed_search
from news_data import load_news

top_k = 10     # скільки сусідів шукаємо
nlist = 141    # IVF: кількість кластерів ≈ sqrt(20 000)
nprobes = [1, 3, 5, 10, 20, 40, nlist]

# 1. Дані: новини і випадкові вектори тієї самої форми
_, _, news_base, news_queries = load_news()
n_vectors, dim = news_base.shape
n_queries = len(news_queries)

rng = np.random.default_rng(42)
random_base = normalize(rng.standard_normal((n_vectors, dim), dtype=np.float32))
random_queries = normalize(rng.standard_normal((n_queries, dim), dtype=np.float32))


# 2. Один і той самий експеримент для будь-яких даних
def experiment(base_vectors, query_vectors):
    result = {}

    # Точні сусіди. FAISS повертає КВАДРАТ відстані L2, тому беремо корінь.
    flat = faiss.IndexFlatL2(dim)
    flat.add(base_vectors)
    squared_distances, neighbor_ids = flat.search(query_vectors, 100)
    distances = np.sqrt(squared_distances)
    exact_ids = neighbor_ids[:, :top_k]
    result["distance_1"] = distances[:, 0].mean()
    result["distance_100"] = distances[:, 99].mean()

    # Індекс IVF
    centroids = faiss.IndexFlatL2(dim)
    ivf = faiss.IndexIVFFlat(centroids, dim, nlist)
    ivf.train(base_vectors)
    ivf.add(base_vectors)

    # У скількох кошиках лежать справжні 10 сусідів?
    _, nearest = centroids.search(base_vectors, 1)
    bucket_of = nearest.ravel()
    bucket_counts = [len(set(bucket_of[ids])) for ids in exact_ids]
    result["buckets"] = np.mean(bucket_counts)

    # Recall і час для різних nprobe
    for nprobe in nprobes:
        ivf.nprobe = nprobe
        found_ids, ms = timed_search(ivf, query_vectors, top_k)
        result[f"recall_{nprobe}"] = recall(found_ids, exact_ids)
        result[f"ms_{nprobe}"] = ms
    return result


rnd = experiment(random_base, random_queries)
news = experiment(news_base, news_queries)

# 3. Друкуємо таблицю: назва, випадкові, новини
rnd_gap = rnd["distance_100"] / rnd["distance_1"] - 1
news_gap = news["distance_100"] / news["distance_1"] - 1

print(f"n={n_vectors:,}, d={dim}, nlist={nlist}, запитів {n_queries}\n")
print(f"{'':<42}{'випадкові':>10}{'новини':>10}")
print(f"{'відстань до 1-го сусіда':<42}{rnd['distance_1']:>10.3f}{news['distance_1']:>10.3f}")
print(f"{'відстань до 100-го сусіда':<42}{rnd['distance_100']:>10.3f}{news['distance_100']:>10.3f}")
print(f"{'100-й далі за 1-го на':<42}{rnd_gap:>10.1%}{news_gap:>10.1%}")
print(f"{'кошиків, де лежать справжні 10 сусідів':<42}{rnd['buckets']:>10.1f}{news['buckets']:>10.1f}\n")

print(f"{'recall@10':<42}{'випадкові':>10}{'новини':>10}   мс/запит (новини)")
for nprobe in nprobes:
    title = f"nprobe={nprobe:3d} ({nprobe / nlist:.1%} кошиків)"
    rnd_recall = rnd[f"recall_{nprobe}"]
    news_recall = news[f"recall_{nprobe}"]
    print(f"{title:<42}{rnd_recall:>10.3f}{news_recall:>10.3f}   {news[f'ms_{nprobe}']:.3f}")
