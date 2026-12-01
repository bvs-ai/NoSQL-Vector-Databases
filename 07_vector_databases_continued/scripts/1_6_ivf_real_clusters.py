# Крок 1.6. (бонус) Що всередині кластерів IVF на справжніх текстах.
"""k-means бачить лише вектори 20 000 новин і нічого не знає про рубрики (World, Sports, Business,
Sci/Tech). Дивимося, чи збіглися його кластери з рубриками і що лежить у кошиках, які IVF
відкриває для запиту.

Запуск:    ./demo.sh step 1.6     (перший раз — кілька хвилин на ембединги, далі секунди)
Очікуємо:  у кластері здебільшого одна рубрика; на випадкових векторах — мішанина ~25% кожної.
"""
from collections import Counter
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from common import normalize
from news_data import load_news

nlist = 141       # IVF: кількість кластерів ≈ sqrt(20 000)

# 1. Дані: новини і, для порівняння, випадкові вектори тієї самої форми
texts, labels, news_vectors, _ = load_news()
n_vectors, dim = news_vectors.shape
rng = np.random.default_rng(42)
noise_vectors = normalize(rng.standard_normal((n_vectors, dim), dtype=np.float32))


def build_ivf(vectors):
    """Повертає індекс IVF, його центроїди і номер кошика для кожного вектора."""
    centroids = faiss.IndexFlatL2(dim)
    ivf = faiss.IndexIVFFlat(centroids, dim, nlist)
    ivf.train(vectors)
    ivf.add(vectors)
    _, nearest = centroids.search(vectors, 1)   # найближчий центроїд = кошик вектора
    return ivf, centroids, nearest.ravel()


def count_labels(ids):
    """Скільки новин кожної рубрики серед цих id, від найчастішої."""
    return Counter(labels[ids]).most_common()


def main_label_share(bucket_of):
    """Яка частка новин належить до головної рубрики свого кошика."""
    hits = 0
    for bucket in range(nlist):
        ids = np.where(bucket_of == bucket)[0]
        if len(ids) > 0:
            main_label, count = count_labels(ids)[0]
            hits += count
    return hits / n_vectors


# 2. Чи збігаються кластери з рубриками?
ivf, centroids, bucket_of = build_ivf(news_vectors)
_, _, noise_bucket_of = build_ivf(noise_vectors)

print(f"{n_vectors:,} новин, d={dim}, nlist={nlist}. Рубрики k-means не бачив.\n")
print("Частка новин, що збіглися з головною рубрикою свого кластера:")
print(f"  справжні ембединги:  {main_label_share(bucket_of):.1%}")
print(f"  випадкові вектори:   {main_label_share(noise_bucket_of):.1%}   (рубрик 4, повна мішанина — трохи більше 25%)\n")


def print_bucket(bucket, distance):
    ids = np.where(bucket_of == bucket)[0]
    shares = [f"{label} {count / len(ids):.0%}" for label, count in count_labels(ids)[:2]]
    print(f"  кошик {bucket:3d}: {len(ids):3d} новин, відстань до центроїда {distance:.2f} — {', '.join(shares)}")


def print_bucket_topic(bucket):
    """Три новини, найближчі до центроїда: це і є «тема» кошика."""
    ids = np.where(bucket_of == bucket)[0]
    centroid = centroids.reconstruct(int(bucket))
    distances = np.linalg.norm(news_vectors[ids] - centroid, axis=1)
    closest = np.argsort(distances)[:3]
    for news_id in ids[closest]:
        print(f"      · {texts[news_id][:75]}")


# 3. Повторюємо пошук IVF по кроках
model = SentenceTransformer("all-MiniLM-L6-v2")
ivf.nprobe = 3

for query in [
    "central bank raises interest rates",
    "football team wins the championship final",
    "new spacecraft sends photos of a planet",
]:
    print(f"Запит: '{query}'")
    query_vector = model.encode([query], normalize_embeddings=True)

    # Крок 1: найближчі центроїди
    distances, buckets = centroids.search(query_vector, 3)
    print_bucket(buckets[0][0], distances[0][0])
    print_bucket_topic(buckets[0][0])
    print_bucket(buckets[0][1], distances[0][1])
    print_bucket(buckets[0][2], distances[0][2])

    # Крок 2: перебір лише всередині цих кошиків
    _, found_ids = ivf.search(query_vector, 1)
    print(f"  → знайдено (nprobe=3): {texts[found_ids[0][0]][:85]}\n")
