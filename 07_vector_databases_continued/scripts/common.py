# Спільні функції для кроків 1.2–1.7: випадкові дані, пошук із секундоміром, recall, розмір індексу.
import time
import faiss
import numpy as np


def random_vectors(count, dim):
    """count випадкових векторів розмірності dim. FAISS працює лише з float32."""
    return np.random.randn(count, dim).astype(np.float32)


def normalize(vectors):
    """Робить довжину кожного вектора рівною 1."""
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def timed_search(index, queries, top_k):
    """Шукає top_k сусідів для кожного запиту. Повертає: id знайдених, мс на один запит."""
    start = time.perf_counter()
    distances, ids = index.search(queries, top_k)
    seconds = time.perf_counter() - start
    return ids, seconds / len(queries) * 1000


def recall(found_ids, exact_ids):
    """Яку частку справжніх сусідів (exact_ids) ми знайшли (found_ids), у середньому на запит."""
    shares = []
    for found, exact in zip(found_ids, exact_ids):
        common_ids = set(found) & set(exact)
        shares.append(len(common_ids) / len(exact))
    return np.mean(shares)


def size_mb(index):
    """Справжній розмір індексу в мегабайтах."""
    return faiss.serialize_index(index).nbytes / 1e6
