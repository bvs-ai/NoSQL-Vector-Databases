# Спільні дані для кроків 1.6 і 1.7: справжні новини AG News та їхні ембединги.
"""20 000 новин (база) + 200 інших новин (запити), модель all-MiniLM-L6-v2, d=384.
Датасет (34 МБ) завантажується з Hugging Face. Ембединги рахуються ОДИН раз і лежать поруч
із моделлю (у контейнері — том hf-cache), далі читаються з диска миттєво.
"""
import html
import json
import os
import re
import time
from pathlib import Path
import numpy as np
from huggingface_hub import hf_hub_download

N_BASE, N_QUERY, MAX_CHARS = 20_000, 200, 200
CACHE = Path(os.getenv("HF_HOME", Path.home() / ".cache" / "huggingface")) / "lecture7_agnews_20200.npy"


def clean(text):
    """Прибираємо залишки HTML: " #39;" → "'", &lt;b&gt; → нічого."""
    text = re.sub(r"\s*#39;", "'", text.replace("\\", " "))
    return re.sub(r"<[^>]*>", "", html.unescape(text))[:MAX_CHARS]


def load_news():
    """→ texts, labels (рубрики), вектори бази, вектори запитів. Запити — новини, яких немає в базі."""
    path = hf_hub_download("SetFit/ag_news", "train.jsonl", repo_type="dataset",
                           revision="ca5ba619eb034211db5f70932b6702efd21e7c73")
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    pick = np.random.default_rng(42).permutation(len(rows))[:N_BASE + N_QUERY]
    texts = [clean(rows[i]["text"]) for i in pick]
    labels = np.array([rows[i]["label_text"] for i in pick])

    if CACHE.exists():
        vectors = np.load(CACHE)
    else:
        import torch
        from sentence_transformers import SentenceTransformer
        torch.set_num_threads(os.cpu_count() or 4)
        print(f"Перший запуск: рахуємо ембединги {len(texts):,} новин (кілька хвилин, лише один раз)...")
        t = time.perf_counter()
        vectors = SentenceTransformer("all-MiniLM-L6-v2").encode(
            texts, batch_size=64, normalize_embeddings=True, show_progress_bar=True).astype(np.float32)
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        tmp = CACHE.with_suffix(".tmp.npy")   # щоб перерваний запис не лишив битий кеш
        np.save(tmp, vectors)
        tmp.replace(CACHE)
        print(f"Готово за {time.perf_counter() - t:.0f} с, збережено в {CACHE}\n")
    return texts, labels, vectors[:N_BASE], vectors[N_BASE:]
