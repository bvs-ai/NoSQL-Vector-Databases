# Крок 2.2. Semantic chunking: межа там, де падає схожість сусідніх речень.
"""Рахуємо схожість кожної пари сусідніх речень і ріжемо там, де вона нижча за поріг (threshold).
Пробуємо пороги 0.6, 0.99, 0.1 і текст із двома різними темами.

Запуск:    ./demo.sh step 2.2
Очікуємо:  0.99 дає 3 чанки, а не 5 (заважає min_chunk_size); 0.1 — один чанк на весь текст.
"""
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")

text = """
This is an example text to test semantic chunking.
Each sentence will be evaluated for similarity with its neighbors.
If the similarity is low, a new chunk begins.
This way, long texts can be divided into meaningful segments.
Semantic chunking is useful for summarization and topic analysis.
"""

two_topics = """
Apache Kafka stores events in partitioned, replicated logs. Producers append messages to topic partitions.
Consumers read partitions in order and track their offsets. Brewing espresso requires finely ground coffee beans.
The water should be around ninety degrees. A good shot takes about twenty-five seconds.
"""


def split_sentences(text):
    parts = text.replace("\n", " ").split(".")
    return [part.strip() for part in parts if part.strip()]


def neighbor_similarities(sentences):
    """Косинусна схожість речень 1↔2, 2↔3, 3↔4 ..."""
    vectors = model.encode(sentences, normalize_embeddings=True)
    # вектори довжини 1, тому скалярний добуток @ і є косинус
    return [float(left @ right) for left, right in zip(vectors, vectors[1:])]


def semantic_chunking(sentences, similarities, threshold, min_chunk_size=50):
    chunks = []
    current = [sentences[0]]
    for sentence, similarity in zip(sentences[1:], similarities):
        topic_changed = similarity < threshold
        long_enough = len(" ".join(current)) >= min_chunk_size
        if topic_changed and long_enough:
            chunks.append(". ".join(current) + ".")   # закриваємо чанк
            current = [sentence]                      # починаємо новий
        else:
            current.append(sentence)
    chunks.append(". ".join(current) + ".")           # останній чанк
    return chunks


def print_similarities(similarities):
    for number, similarity in enumerate(similarities, start=1):
        print(f"  {number}↔{number + 1}: {similarity:.3f}")


# 1. Числа, за якими ріжемо
sentences = split_sentences(text)
similarities = neighbor_similarities(sentences)
print("Косинусна схожість сусідніх речень:")
print_similarities(similarities)

# 2. Поріг 0.6
print("\nthreshold=0.6:")
chunks = semantic_chunking(sentences, similarities, threshold=0.6)
for number, chunk in enumerate(chunks, start=1):
    print(f"\n[Chunk {number}]\n{chunk}")

# 3. Крайні пороги
for threshold in [0.99, 0.1]:
    chunks = semantic_chunking(sentences, similarities, threshold)
    print(f"\nthreshold={threshold}: чанків {len(chunks)}")

chunks = semantic_chunking(sentences, similarities, threshold=0.99, min_chunk_size=0)
print("\nmin_chunk_size=0, threshold=0.99: чанків", len(chunks))

# 4. Текст із двома темами: тут межа очевидна
sentences = split_sentences(two_topics)
similarities = neighbor_similarities(sentences)
print("\nДві теми в одному тексті — Kafka і кава. Схожість сусідніх речень:")
print_similarities(similarities)

chunks = semantic_chunking(sentences, similarities, threshold=0.3)
for number, chunk in enumerate(chunks, start=1):
    print(f"[Chunk {number}] {chunk}")
