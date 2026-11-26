# Крок 4.2. Pinecone: пошук без фільтра і з фільтрами за метаданими.
import os
import sys
from pinecone import Pinecone
from sentence_transformers import SentenceTransformer

API_KEY = os.getenv("PINECONE_API_KEY")   # з файлу demo_author/.env (README, частина 4)
if not API_KEY or API_KEY.endswith("your_key_here"):   # порожньо або шаблон з .env.example
    sys.exit("Немає PINECONE_API_KEY: створіть ключ на app.pinecone.io, виконайте cp .env.example .env,\n"
             "впишіть ключ у .env і виконайте ./demo.sh up. Див. README, частина 4.")
INDEX_NAME = "articles-index"

pc = Pinecone(api_key=API_KEY)
model = SentenceTransformer("all-MiniLM-L6-v2")
index = pc.Index(INDEX_NAME)

query = "neural network architectures for images"
query_vec = model.encode(query, normalize_embeddings=True).tolist()

print(f"Запит: '{query}'")
print()

print("=" * 55)
print("1. Без фільтра")
print("=" * 55)
results = index.query(
    namespace="science",
    vector=query_vec,
    top_k=3,
    include_metadata=True,
)
# Числа в метаданих Pinecone зберігає як float (2018 → 2018.0), тому рік виводимо через int()
for match in results.matches:
    print(f"  [{match.score:.4f}] [{match.metadata['topic']}] "
          f"{match.metadata['title']} ({int(match.metadata['year'])})")

print()
print("=" * 55)
print("2. Тільки Computer Vision + рік >= 2020")
print("=" * 55)
results = index.query(
    namespace="science",
    vector=query_vec,
    top_k=3,
    include_metadata=True,
    filter={
        "$and": [
            {"topic": {"$eq": "cv"}},
            {"year":  {"$gte": 2020}},
        ]
    },
)
for match in results.matches:
    print(f"  [{match.score:.4f}] [{match.metadata['topic']}] "
          f"{match.metadata['title']} ({int(match.metadata['year'])})")

print()
print("=" * 55)
print("3. NLP або ML (оператор $in)")
print("=" * 55)
results = index.query(
    namespace="science",
    vector=query_vec,
    top_k=3,
    include_metadata=True,
    filter={"topic": {"$in": ["nlp", "ml"]}},
)
for match in results.matches:
    print(f"  [{match.score:.4f}] [{match.metadata['topic']}] "
          f"{match.metadata['title']} ({int(match.metadata['year'])})")

print()
print("score у Pinecone — це cosine similarity (більше = краще).")
print("Такий самий сенс як у Qdrant. Відрізняється від Chroma (там distance).")
