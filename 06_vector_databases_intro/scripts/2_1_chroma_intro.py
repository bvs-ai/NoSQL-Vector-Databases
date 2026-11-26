# Крок 2.1. Chroma у процесі Python: колекція, документи, пошук; дані на диску.
import chromadb

# PersistentClient зберігає дані на диск — вони переживають перезапуск
client = chromadb.PersistentClient(path="./my_vectordb")

# get_or_create — ідемпотентно: якщо колекція є — відкриває, ні — створює
collection = client.get_or_create_collection(
    name="demo",
    metadata={"hnsw:space": "cosine"}  # задаємо метрику
)

# Додаємо документи — Chroma сама рахує ембеддинги вбудованою моделлю.
collection.upsert(
    ids=["id-1", "id-2", "id-3", "id-4"],
    documents=[
        "Transformers revolutionized natural language processing.",
        "Neural networks learn from large datasets.",
        "Relational databases store data in tables.",
        "The cat is sleeping on the sofa.",  # явно стороння фраза — орієнтир «нерелевантно»
    ],
)

# Шукаємо — рядок запиту теж перетворюється на вектор автоматично
query = "How does machine learning work?"
print(f"Запит: '{query}'")
print()
results = collection.query(
    query_texts=[query],
    n_results=4,  # усі документи — щоб бачити розрив між релевантним і стороннім
)

print("Результати пошуку (cosine distance: менше = схожіше, 0 … 2):")
for doc, dist in zip(results["documents"][0], results["distances"][0]):
    print(f"  [{dist:.4f}] {doc}")

print()
print(f"Дані збережено в ./my_vectordb")
print(f"Спробуйте перезапустити скрипт — дані залишаться.")
