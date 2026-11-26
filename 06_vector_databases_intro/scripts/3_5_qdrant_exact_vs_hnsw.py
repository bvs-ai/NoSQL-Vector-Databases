# Крок 3.5. Точний перебір проти HNSW на 200 000 векторів: час і recall.
"""На 10 статтях Qdrant навіть не будує граф HNSW: indexed_vectors_count = 0, пошук — повний перебір.
Тут ми завантажуємо 200 000 синтетичних векторів розмірності 384 і порівнюємо:
  - exact=True  — повний перебір (точний kNN);
  - звичайний пошук — по графу HNSW (ANN).
Міряємо час на сервері (поле time у відповіді REST — без мережі й Python) і recall@10: скільки з 10 справжніх найближчих сусідів знайшов HNSW.
Дані — «теми»: 20 випадкових центрів і точки навколо них. Так поводяться і справжні
ембединги: схожі тексти збираються у хмарки. Рівномірно випадкові вектори брати не варто:
у 384 вимірах усі точки майже на однаковій відстані одна від одної, і будь-який ANN там
виглядає погано (recall ~0.3) — це властивість даних, а не HNSW.
"""
import os
import time
import httpx
import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, OptimizersConfigDiff

client = QdrantClient(host=os.getenv("QDRANT_HOST", "localhost"), port=6333, timeout=120)
COLLECTION = "random_200k"
N, DIM, K, QUERIES = 200_000, 384, 10, 50
REST = f"http://{os.getenv('QDRANT_HOST', 'localhost')}:6333"

rng = np.random.default_rng(42)
CENTERS = int(os.getenv("CENTERS", "20"))  # кількість «тем»
NOISE = float(os.getenv("NOISE", "2.0"))  # шум навколо центру теми: більше — хмарки розмиваються
centers = rng.standard_normal((CENTERS, DIM)).astype(np.float32)

def sample(n):
    # точка = центр теми + шум; нормалізуємо, як роблять ембединг-моделі
    v = centers[rng.integers(0, CENTERS, n)] + NOISE * rng.standard_normal((n, DIM)).astype(np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)

data = sample(N)

if client.collection_exists(COLLECTION):
    client.delete_collection(COLLECTION)
# indexing_threshold: сегмент, менший за поріг (типово ~10 МБ векторів), Qdrant не індексує —
# там перебір і так швидкий. Наші 200k розкладаються на кілька сегментів, кожен менший за поріг,
# тому знижуємо поріг, інакше HNSW так і не з'явиться.
client.create_collection(
    COLLECTION,
    vectors_config=VectorParams(size=DIM, distance=Distance.COSINE),
    optimizers_config=OptimizersConfigDiff(indexing_threshold=1000),  # КБ
)

t = time.time()
client.upload_collection(COLLECTION, vectors=data, ids=list(range(N)), batch_size=1000)
print(f"Завантажено {N} векторів за {time.time() - t:.1f} с")

# Граф HNSW будується у фоні (оптимізатор). Чекаємо, поки всі вектори проіндексуються.
t = time.time()
while True:
    info = client.get_collection(COLLECTION)
    if (info.status.value == "green" and info.optimizer_status == "ok"
            and (info.indexed_vectors_count or 0) >= N):
        break
    if time.time() - t > 300:
        raise SystemExit(f"HNSW не побудовано за 5 хв: indexed_vectors_count = {info.indexed_vectors_count}")
    time.sleep(1)
print(f"HNSW побудовано за {time.time() - t:.1f} с: indexed_vectors_count = {info.indexed_vectors_count}")
print()

queries = sample(QUERIES)

http = httpx.Client(base_url=REST, timeout=60)

def run(params):
    # REST-запит напряму: у відповіді Qdrant повертає time — скільки секунд пошук ішов на сервері
    ids, server_s = [], 0.0
    for q in queries:
        r = http.post(f"/collections/{COLLECTION}/points/query",
                      json={"query": q.tolist(), "limit": K, "params": params}).json()
        ids.append({p["id"] for p in r["result"]["points"]})
        server_s += r["time"]
    return ids, server_s / QUERIES * 1000

run({})  # прогрів

exact_ids, exact_ms = run({"exact": True})
print(f"Точний перебір (exact=True):  {exact_ms:6.2f} мс на запит, recall@{K} = 1.000 за визначенням")
for ef in (None, 256):
    ids, ms = run({} if ef is None else {"hnsw_ef": ef})
    recall = np.mean([len(e & h) / K for e, h in zip(exact_ids, ids)])
    label = "HNSW, ef за замовчуванням" if ef is None else f"HNSW, hnsw_ef={ef}"
    print(f"{label:<28} {ms:6.2f} мс на запит, recall@{K} = {recall:.3f}")
print()
print("recall — частка справжніх 10 сусідів, яку знайшов граф. Більший ef — ширший обхід графа:")
print("точніше, але повільніше. Це і є ціна наближеного пошуку.")

client.delete_collection(COLLECTION)
print(f"\nКолекцію {COLLECTION} видалено.")
