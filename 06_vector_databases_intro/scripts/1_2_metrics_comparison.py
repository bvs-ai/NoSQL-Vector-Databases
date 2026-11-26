# Крок 1.2. Три метрики (cosine, L2, dot product) на векторах у 2D і нормалізація.
import numpy as np

# Cosine calculation based on the formula: a·b = |a|·|b|·cos θ
def cosine_similarity(a, b):
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

def cosine_distance(a, b):
    return 1 - cosine_similarity(a, b)

# Euclidean distance in a 2-dimensional Lebesgue space (L²)
def l2_distance(a, b):
    return float(np.linalg.norm(a - b))

# Dot product (scalar product) in a 2-dimensional Euclidean space
def dot_product(a, b):
    return float(np.dot(a, b))

# Три вектори у 2D — легко візуалізувати
a = np.array([1.0, 0.0])       # вправо
b = np.array([3.0, 0.0])       # теж вправо, але довший
c = np.array([0.0, 1.0])       # вгору

print("=" * 55)
print("Вектор a = [1, 0]  — вправо")
print("Вектор b = [3, 0]  — теж вправо, але довший")
print("Вектор c = [0, 1]  — вгору (перпендикулярний a і b)")
print("=" * 55)


print()
print("Cosine Similarity — кут між векторами")
print("  ▲ більше = схожіше · шкала −1 … 1 · ідеал 1 (один напрямок)")
print(f"  cosine(a, b) = {cosine_similarity(a, b):.4f}  ← один напрямок → максимум")
print(f"  cosine(a, c) = {cosine_similarity(a, c):.4f}  ← перпендикуляр → нуль")

print()
print("Cosine Distance = 1 − cosine — той самий кут, шкала перевернута (так рахує Chroma)")
print("  ▼ менше = схожіше · шкала 0 … 2 · ідеал 0")
print(f"  cosine_dist(a, b) = {cosine_distance(a, b):.4f}  ← один напрямок → нуль")
print(f"  cosine_dist(a, c) = {cosine_distance(a, c):.4f}  ← перпендикуляр → одиниця")

print()
print("L2 Distance — відстань між кінцями стрілок")
print("  ▼ менше = схожіше · шкала 0 … ∞ · ідеал 0 (точки збігаються)")
print(f"  L2(a, b) = {l2_distance(a, b):.4f}  ← b довший, значить вони далеко один від одного")
print(f"  L2(a, c) = {l2_distance(a, c):.4f}  ← однакова довжина, різний напрямок")

print()
print("Dot Product — кут × довжини")
print("  ▲ більше = схожіше · шкала без меж · «ідеалу» немає: довший вектор дає більше")
print(f"  dot(a, b) = {dot_product(a, b):.4f}  ← b довший → більше")
print(f"  dot(a, c) = {dot_product(a, c):.4f}  ← перпендикуляр → нуль")

print()
print("=" * 55)
print("Що відбувається після нормалізації?")
print("=" * 55)

# Ділимо вектор на його довжину: a / |a|. Напрямок лишається, довжина стає 1
a_n = a / np.linalg.norm(a)
b_n = b / np.linalg.norm(b)

print(f"\nПісля нормалізації: a_n = {a_n}, b_n = {b_n}")
print("Вони збіглися — обидва [1, 0]")
print(f"  L2(a_n, b_n)     = {l2_distance(a_n, b_n):.4f}  ← 0, ідентичні")
print(f"  cosine(a_n, b_n) = {cosine_similarity(a_n, b_n):.4f}  ← 1, ідентичні")
print(f"  dot(a_n, b_n)    = {dot_product(a_n, b_n):.4f}  ← теж 1")
print()
print("Висновок: на нормалізованих векторах усі три метрики дають однаковий ПОРЯДОК результатів.")
print("Тому багато моделей нормалізують ембеддинги при генерації — і використовують dot product для швидкості.")
