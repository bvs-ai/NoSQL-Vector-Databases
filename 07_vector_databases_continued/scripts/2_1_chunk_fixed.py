# Крок 2.1. Fixed-size chunking: RecursiveCharacterTextSplitter.
"""Ріжемо один текст на чанки до 200 символів трьома способами й дивимося, коли сусідні чанки
перекриваються. Щоразу змінюємо лише один параметр.

Запуск:    ./demo.sh step 2.1
Очікуємо:  рядки + overlap 50 → перекриття 0; рядки + overlap 100 → цілий рядок; слова + overlap 50 → 42–47 символів.
"""
from langchain_text_splitters import RecursiveCharacterTextSplitter

text = """
Large language models have transformed natural language processing. They are trained
on vast corpora of text and can perform tasks ranging from translation to code generation.
BERT introduced bidirectional context modelling, while GPT-style models use causal
(left-to-right) attention. The scaling laws suggest that larger models trained on more data
tend to perform better across benchmarks. However, inference costs scale accordingly,
making efficient deployment a critical engineering challenge.
""".strip()


def find_overlap(left, right):
    """Найдовший кінець left, з якого починається right."""
    for length in range(min(len(left), len(right)), 0, -1):
        ending = left[-length:]
        if right.startswith(ending):
            return ending
    return ""


def split(separators, chunk_overlap):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=200,
        chunk_overlap=chunk_overlap,
        separators=separators,
    )
    return splitter.split_text(text)


def print_overlaps(title, chunks):
    print(f"\n{title}: чанків {len(chunks)}, перекриття на межах:")
    for number, (left, right) in enumerate(zip(chunks, chunks[1:]), start=1):   # пари сусідніх чанків
        overlap = find_overlap(left, right).replace("\n", " ")
        print(f"  {number}→{number + 1}: {len(overlap):2d} символів «{overlap}»")


by_lines = ["\n\n", "\n", ". ", " ", ""]   # ієрархія: абзац → рядок → речення → слово → символ
by_words = [" ", ""]

# 1. Основна нарізка: абзаців немає, тому сплітер ріже за рядками
chunks = split(by_lines, chunk_overlap=50)
print(f"Довжина тексту: {len(text)} символів, чанків: {len(chunks)}")
print(f"Довжини рядків: {[len(line) for line in text.splitlines()]}\n")
for number, chunk in enumerate(chunks, start=1):
    print(f"--- Chunk {number} ({len(chunk)} chars) ---")
    print(chunk)

# 2. Коли є перекриття? У наступний чанк переносяться лише ЦІЛІ шматки, не довші за chunk_overlap.
#    Рядки довші за 50, тому не перенеслося нічого.
print_overlaps("Рядки, overlap=50", chunks)

# 3. Проти пункту 2 змінюємо лише chunk_overlap: рядок (до 91 символу) влазить у 100
print_overlaps("Рядки, overlap=100", split(by_lines, chunk_overlap=100))

# 4. Проти пункту 2 змінюємо лише розділювачі: шматки тепер слова, і в 50 символів їх влазить кілька
print_overlaps("Слова, overlap=50", split(by_words, chunk_overlap=50))
