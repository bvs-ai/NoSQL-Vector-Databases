# Крок 1.3. Семантичний пошук по корпусу з 6 речень.
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")

# Наша "база знань" — кілька речень із різних тематичних областей
corpus = [
    "A cat is sleeping on the couch.",
    "The feline is resting on the sofa.",
    "Dogs love to play fetch in the park.",
    "The stock market crashed this morning.",
    "Neural networks learn from large datasets.",
    "My dog enjoys running and jumping.",
]

query = "A kitten is lying on the sofa."

corpus_emb = model.encode(corpus)   # 6 речень → матриця 6 × 384
query_emb  = model.encode(query)    # запит → вектор 384 (та сама модель!)

scores = cosine_similarity([query_emb], corpus_emb)[0]   # схожість запиту з кожним реченням: 6 чисел
# print(f"scores: {scores}")
ranked = np.argsort(scores)[::-1]                        # індекси від найсхожішого до найменш схожого
# print(f"ranked: {ranked}")

print(f"Запит: '{query}'")
print()
print("Результати (за спаданням релевантності):")
for rank, idx in enumerate(ranked, 1):
    bar = "█" * int(max(scores[idx], 0) * 30)
    print(f"{rank}. [{scores[idx]:+.4f}] {bar}")
    print(f"   {corpus[idx]}")
    print()
