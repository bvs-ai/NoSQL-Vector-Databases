# Крок 2.2. Завантаження articles.csv у Chroma зі своєю моделлю ембедингів.
import csv
import json
import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

# Підключаємо нашу модель як функцію ембеддингу
embedding_fn = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")

client = chromadb.PersistentClient(path="./articles_db")

# Пересоздаємо колекцію для чистоти експерименту
try:
    client.delete_collection("articles")
except Exception:
    pass  # колекції ще немає
collection = client.create_collection(
    name="articles",
    embedding_function=embedding_fn,
    metadata={"hnsw:space": "cosine"}
)

# Завантажуємо дані з CSV
ids, documents, metadatas = [], [], []
with open("articles.csv", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        ids.append(row["id"])
        documents.append(f"{row['title']}. {row['text']}")  # об'єднуємо заголовок і текст
        metadatas.append({
            "title": row["title"],
            "topic": row["topic"],
            "year":  int(row["year"]),
            "lang":  row["lang"],
        })

collection.add(ids=ids, documents=documents, metadatas=metadatas)

print(f"Завантажено {collection.count()} статей у колекцію 'articles'")
print()

# Перевіряємо: шукаємо без фільтрів
results = collection.query(
    query_texts=["how do transformers process text"],
    n_results=3,
    include=["documents", "metadatas", "distances"],
)

print(f"Результати пошуку: {results}")
print(f"Результати пошуку JSON: {json.dumps(results, indent=2, ensure_ascii=False, default=str)}")

print("Топ-3 за запитом 'how do transformers process text':")
for doc, meta, dist in zip(
    results["documents"][0],
    results["metadatas"][0],
    results["distances"][0]
):
    print(f"  [{dist:.4f}] ({meta['topic']}, {meta['year']}) {meta['title']}")
