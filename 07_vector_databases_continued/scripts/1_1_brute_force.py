# Крок 1.1. Чому точний перебір (brute-force) не працює на мільярді векторів.
"""Рахуємо «на дошці», потім міряємо на справжньому залізі й множимо до мільярда.

Запуск:    ./demo.sh step 1.1
Очікуємо:  десятки мілісекунд на 100 000 векторів → хвилини на 1 млрд; пам'ять ~3 ТБ.
"""
import time
import faiss
import numpy as np

BILLION = 1_000_000_000

dim = 768              # розмірність вектора
n_vectors = 100_000    # векторів у базі
n_queries = 20         # запитів
top_k = 10             # скільки сусідів шукаємо

print("Рахуємо на дошці:")
print("  1 000 000 000 векторів × 1 мкс = 1 000 с ≈ 16.7 хв на один запит")
print("  При 100 запитах на секунду → потрібно в 100 000 разів швидше.\n")

# 1. Дані: випадкові числа. Перебору байдуже, що в векторах: роботи стільки ж.
rng = np.random.default_rng(42)
base_vectors = rng.standard_normal((n_vectors, dim), dtype=np.float32)
query_vectors = rng.standard_normal((n_queries, dim), dtype=np.float32)

# 2. Індекс: Flat = вектори лежать підряд, L2 = евклідова відстань.
index = faiss.IndexFlatL2(dim)
index.add(base_vectors)

# 3. Пошук по одному запиту, як у живому сервісі.
start = time.perf_counter()
for query in query_vectors:
    index.search(query.reshape(1, dim), top_k)   # FAISS чекає матрицю, навіть якщо запит один
seconds_per_query = (time.perf_counter() - start) / n_queries

# 4. Множимо результат до мільярда векторів.
nanoseconds_per_vector = seconds_per_query / n_vectors * 1e9
seconds_per_billion = seconds_per_query / n_vectors * BILLION
terabytes = BILLION * dim * 4 / 1e12         # float32 = 4 байти

print(f"Міряємо: точний перебір {n_vectors:,} векторів d={dim}, потоків FAISS: {faiss.omp_get_max_threads()}")
print(f"  один запит:              {seconds_per_query * 1000:.1f} мс")
print(f"  одне порівняння:         {nanoseconds_per_vector:.1f} нс (SIMD, не 1 мкс)")
print(f"  екстраполяція на 1 млрд: {seconds_per_billion:.0f} с ≈ {seconds_per_billion / 60:.1f} хв на запит")
print(f"  пам'ять під 1 млрд векторів float32: {terabytes:.1f} ТБ")
print("\nНавіть з SIMD перебір мільярда — хвилини і терабайти RAM. Звідси ANN-індекси.")
