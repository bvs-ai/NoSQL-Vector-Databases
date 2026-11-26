# Крок 1.1. Перші ембединги: речення → 384 числа, відстані між реченнями; англомовна vs багатомовна модель.
from sentence_transformers import SentenceTransformer
import numpy as np

model = SentenceTransformer("all-MiniLM-L6-v2")

sentences = [
    "Кіт спить на дивані.",
    "Пухнасте кошеня лежить на дивані.",
    "Фондовий ринок обвалився сьогодні вранці.",
]

embeddings = model.encode(sentences)

print(f"Форма масиву ембеддингів: {embeddings.shape}")
print(f"Розмірність одного вектора: {embeddings.shape[1]}")
print(f"Тип даних: {embeddings.dtype}")
print(f"\nПерші 8 компонент першого вектора:")
print(f"{embeddings[0][:8]}")
print()

# Дивимося на числа — вони нічого не значать самі по собі
# Важливі лише відстані між векторами
print("Важливо не значення компонент, а відстані між векторами:")
print()

# Евклідова відстань
def l2(a, b):
    return float(np.linalg.norm(a - b))

pairs = [(0, 1, "кіт ↔ кошеня"), (0, 2, "кіт ↔ ринок"), (1, 2, "кошеня ↔ ринок")]
for i, j, label in pairs:
    d = l2(embeddings[i], embeddings[j])
    print(f"  L2({label}) = {d:.4f}")

# --- Ті самі речення англійською --------------------------------------------------
# all-MiniLM-L6-v2 навчена на англійських текстах. Українською вона «розуміє» гірше,
# тому різниця відстаней вище скромна. Англійською картина значно чіткіша.
print()
print("Те саме англійською (модель навчена на англійських текстах):")
en = [
    "The cat is sleeping on the sofa.",
    "A fluffy kitten is lying on the sofa.",
    "The stock market crashed this morning.",
]
en_emb = model.encode(en)
for i, j, label in [(0, 1, "cat ↔ kitten"), (0, 2, "cat ↔ market"), (1, 2, "kitten ↔ market")]:
    print(f"  L2({label}) = {l2(en_emb[i], en_emb[j]):.4f}")

# --- Ті самі українські речення, багатомовна модель --------------------------------
# paraphrase-multilingual-MiniLM-L12-v2 навчена на парах перекладів 50+ мов, зокрема української.
# Розмірність та сама (384). Але вектори цієї моделі НЕ нормалізовані (довжина ≠ 1), тому
# нормалізуємо їх: тоді шкала L2 така сама, як у першому блоці (all-MiniLM-L6-v2 нормалізує сама).
print()
print("Ті самі українські речення, багатомовна модель paraphrase-multilingual-MiniLM-L12-v2:")
uk_model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
uk_emb = uk_model.encode(sentences, normalize_embeddings=True)
for i, j, label in pairs:
    print(f"  L2({label}) = {l2(uk_emb[i], uk_emb[j]):.4f}")
