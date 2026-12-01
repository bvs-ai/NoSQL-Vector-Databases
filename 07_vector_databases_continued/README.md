# Лекція 7. Практика: ANN-індекси, chunking, гібридний пошук

Три частини, 14 кроків:

1. FAISS: чому точний перебір (brute-force) не працює на мільярдах векторів; HNSW, IVF, IVF+PQ —
   що дає кожен параметр для recall, швидкості й пам'яті;
2. chunking: fixed-size, semantic, parent-child;
3. гібридний пошук: BM25, RRF вручну, те саме в Qdrant.

Середовище: Qdrant 1.15 у Docker і контейнер `ann-py` з Python 3.12 та всіма бібліотеками
(faiss-cpu, sentence-transformers, rank-bm25, langchain-text-splitters, qdrant-client). Скрипти можна
запускати двома способами:

- **у контейнері** `ann-py`, і тоді на свою машину нічого ставити не треба;
- **на своїй машині**: `pip install -r scripts/requirements.txt`, далі
  `python 1_2_hnsw.py` у папці `scripts/`. Qdrant доступний на `localhost:6333`.

Усі команди виконуються через `./demo.sh`. Кожна його команда — це одна звичайна команда `docker`:
скрипт спершу друкує її (рядок з `$`), а потім виконує. На Windows запускайте з WSL або Git Bash.

Кожен крок — окремий файл у `scripts/` з номером кроку в імені: `./demo.sh step 1.2` запускає
`scripts/1_2_hnsw.py`. Кроки не залежать один від одного, Qdrant потрібен лише для 3.3 і 3.4.

**Як читати код.** Скрипти написані зверху вниз, частини пронумеровані: `# 1. Дані`,
`# 2. Еталон`, `# 3. Індекс`… У частині 1 ті самі речі звуться однаково:

| Ім'я | Що це |
| --- | --- |
| `base_vectors`, `query_vectors` | база і запити (у документації FAISS і конспекті — `xb` і `xq`) |
| `dim`, `n_vectors`, `top_k` | розмірність вектора, кількість векторів, скільки сусідів шукаємо (у теорії `d`, `n`, `k`) |
| `hnsw_M`, `pq_m` | `M` з теорії HNSW (ребер на вершину) і `m` з теорії PQ (на скільки частин ділимо вектор) |
| `flat`, `exact_ids` | точний перебір і справжні сусіди, які він знайшов |
| `found_ids` | що знайшов наближений індекс |

Повторювані функції (`timed_search` — пошук із секундоміром, `recall` — частка знайдених сусідів)
лежать у `scripts/common.py`. Прочитайте його один раз перед кроком 1.2.

| Крок | Файл | Статус | Що робимо |
| --- | --- | --- | --- |
| 1.1 | `1_1_brute_force.py` | основне | рахуємо і міряємо точний перебір, екстраполюємо на 1 млрд |
| 1.2 | `1_2_hnsw.py` | основне | HNSW: як `efSearch` впливає на recall і час |
| 1.3 | `1_3_ivf.py` | основне | IVF: `train()`, `nprobe`, що буде при `nprobe = nlist` |
| 1.4 | `1_4_ivfpq.py` | основне | IVF+PQ: стиснення пам'яті, як `m` впливає на recall |
| 1.5 | `1_5_compare_clustered.py` | **бонус** | усі індекси на даних, схожих на справжні ембединги: recall, час, МБ |
| 1.6 | `1_6_ivf_real_clusters.py` | **бонус** | що лежить у кошиках IVF на справжніх новинах |
| 1.7 | `1_7_ivf_random_vs_real.py` | **бонус** | той самий IVF: випадкові вектори проти справжніх ембедингів |
| 2.1 | `2_1_chunk_fixed.py` | основне | `RecursiveCharacterTextSplitter`, межі й перекриття |
| 2.2 | `2_2_chunk_semantic.py` | основне | semantic chunking, поріг схожості |
| 2.3 | `2_3_chunk_parent_child.py` | **бонус** | пошук по дочірніх чанках, контекст з батьківського |
| 3.1 | `3_1_bm25.py` | основне | BM25 знаходить точні слова і числа |
| 3.2 | `3_2_rrf_manual.py` | основне | RRF вручну, порівняння зі зваженою сумою |
| 3.3 | `3_3_qdrant_hybrid.py` | основне | dense + sparse + RRF у Qdrant; sparse з IDF |
| 3.4 | `3_4_qdrant_hybrid_server.py` | **бонус** | той самий гібрид, але BM25, IDF і RRF рахує Qdrant |

Бонуси можна пропустити: основна лінія заняття від цього не постраждає. Беріться за них наприкінці.

| Бонус | Про що | Кому і коли |
| --- | --- | --- |
| 1.5 `1_5_compare_clustered.py` | чому на випадкових векторах recall низький і як індекси поводяться на «справжніх» даних; re-ranking для PQ | після кроку 1.4, якщо цифри recall здалися підозріло низькими |
| 1.6 `1_6_ivf_real_clusters.py`, 1.7 `1_7_ivf_random_vs_real.py` | кластери IVF на справжніх текстах: теми в кошиках, recall проти випадкових даних | після кроку 1.3; перший запуск 1.6 — кілька хвилин (ембединги), запустіть заздалегідь |
| 2.3 `2_3_chunk_parent_child.py` | повний цикл parent-child: пошук по малих чанках, у LLM іде великий | після кроку 2.2 |
| 3.4 `3_4_qdrant_hybrid_server.py` | гібрид ближче до продакшну: на сервер іде текст, а не sparse-вектор | після кроку 3.3 |

Реальні виводи нижче — з прогону 30.11.2026 (Qdrant 1.15.5, faiss-cpu 1.16.0,
sentence-transformers 5.1.1, rank-bm25 0.2.2, langchain-text-splitters 1.1.3, qdrant-client 1.15.1;
FAISS на 4 потоках); кроки 1.6, 1.7, 2.1 і 3.2–3.4 — з прогону 01.12.2026. Час залежить від машини, recall і розміри — ні (виняток — кроки 3.3 і 3.4: там
порядок документів з однаковим скором щоразу інший).

---

## Запуск

```bash
./demo.sh up
```

Перший запуск займає 3–5 хвилин: контейнер `ann-py` встановлює torch (CPU), faiss та інші бібліотеки
у віртуальне середовище на томі `venv`. Наступні запуски тривають секунди. Хід встановлення
видно в `./demo.sh logs`.

Модель `all-MiniLM-L6-v2` (~80 МБ) завантажується з Hugging Face під час першого запуску кроку
з ембедингами (1.6, 1.7, 2.2, 2.3, 3.2 або 3.3) і кешується в томі `hf-cache`.

Перевірка Qdrant:

```bash
curl http://localhost:6333/collections
# {"result":{"collections":[]},"status":"ok",...}
```

Dashboard Qdrant: <http://localhost:6333/dashboard>.

---

## Частина 1. FAISS: живі експерименти з індексами

### 1.1 Чому brute-force не працює

```bash
./demo.sh step 1.1
```
```
Рахуємо на дошці:
  1 000 000 000 векторів × 1 мкс = 1 000 с ≈ 16.7 хв на один запит
  При 100 запитах на секунду → потрібно в 100 000 разів швидше.

Міряємо: точний перебір 100,000 векторів d=768, потоків FAISS: 4
  один запит:              29.2 мс
  одне порівняння:         292.1 нс (SIMD, не 1 мкс)
  екстраполяція на 1 млрд: 292 с ≈ 4.9 хв на запит
  пам'ять під 1 млрд векторів float32: 3.1 ТБ

Навіть з SIMD перебір мільярда — хвилини і терабайти RAM. Звідси ANN-індекси.
```

На що дивитися:
- справжнє порівняння вийшло **у 3–4 рази швидшим** за 1 мкс з підрахунку на дошці: FAISS рахує
  відстані SIMD-інструкціями. Висновок від цього не змінюється: **хвилини на один
  запит** і **3 ТБ пам'яті**;
- ANN (Approximate Nearest Neighbor) жертвує частиною точності заради швидкості на порядки.
  Точність вимірюють через **recall@k**: яку частку справжніх k найближчих сусідів знайшов індекс.

У кроках 1.2–1.5 і 1.7 еталон — `IndexFlatL2`, тобто точний перебір. Recall рахуємо як перетин
множини id, яку повернув індекс, з множиною id від еталона.

### 1.2 HNSW: вплив efSearch на recall

```bash
./demo.sh step 1.2          # 5 запитів
./demo.sh step 1.2 200      # 200 запитів — recall стабільніший
```
```
Граф HNSW на 100,000 векторів побудовано за 7.2 с; запитів: 5

efSearch=  16 → recall@10 = 0.320   (0.09 мс/запит)
efSearch=  32 → recall@10 = 0.400   (0.09 мс/запит)
efSearch=  64 → recall@10 = 0.620   (0.15 мс/запит)
efSearch= 128 → recall@10 = 0.740   (0.24 мс/запит)
efSearch= 256 → recall@10 = 0.840   (0.47 мс/запит)
efSearch= 512 → recall@10 = 0.900   (0.78 мс/запит)
```
З 200 запитами:
```
efSearch=  16 → recall@10 = 0.287   (0.02 мс/запит)
efSearch=  32 → recall@10 = 0.420   (0.04 мс/запит)
efSearch=  64 → recall@10 = 0.558   (0.07 мс/запит)
efSearch= 128 → recall@10 = 0.713   (0.12 мс/запит)
efSearch= 256 → recall@10 = 0.835   (0.23 мс/запит)
efSearch= 512 → recall@10 = 0.920   (0.44 мс/запит)
```

Параметри:
- `M=32`: скільки ребер у кожної вершини графа. Більше M дає вищий recall і більше RAM;
- `efConstruction=64`: якість побудови графа. Задається **до** `add`, потім не змінюється;
- `efSearch`: розмір черги кандидатів під час пошуку. Змінюється будь-коли, без перебудови.

На що дивитися:
- **кожне подвоєння `efSearch` майже подвоює час**, а recall після 128 додає все менше: +0.16, +0.12, +0.09.
  Це і є спадна віддача;
- на 5 запитах recall стрибає (один запит = 0.2 від середнього), тому для висновків беріть
  більше запитів;
- recall тут низький (0.56 при `efSearch=64`) через **дані**, а не через HNSW. Вектори
  `np.random.randn` — випадкові точки у 128 вимірах, без кластерів. Там усі точки майже на однаковій
  відстані одна від одної, і 10-й сусід ледве відрізняється від сотого. Справжні ембединги
  збираються в хмарки за темами. На таких даних `efSearch=64` дає recall 0.998, див. бонус
  (крок 1.5).

### 1.3 IVF: кластеризація простору

```bash
./demo.sh step 1.3
```
```
is_trained до train(): False
is_trained після train(): True  (k-means за 0.6 с)
Recall@10 (nprobe=30): 0.380

100 запитів. Точний перебір: 1.00 мс/запит
  nprobe=  1 ( 0.3% кластерів) → recall@10 = 0.030   0.01 мс/запит
  nprobe= 10 ( 3.3% кластерів) → recall@10 = 0.168   0.05 мс/запит
  nprobe= 30 (10.0% кластерів) → recall@10 = 0.372   0.13 мс/запит
  nprobe=100 (33.3% кластерів) → recall@10 = 0.730   0.42 мс/запит
  nprobe=300 (100.0% кластерів) → recall@10 = 1.000   1.16 мс/запит
```

На що дивитися:
- `train()` обов'язковий: він запускає k-means і шукає `nlist` центроїдів. Без нього `add`
  видасть помилку. HNSW і Flat навчання не потребують;
- правило `nlist ≈ sqrt(n)`: для 100 000 векторів це ~300 кластерів;
- **відповідь на запитання «що буде, якщо `nprobe = nlist`?»**: recall = 1.0, тобто точний
  пошук, але час 1.16 мс, **повільніше за звичайний перебір** (1.00 мс). Переглянули всі кластери
  і ще заплатили за пошук найближчих центроїдів. Сенс IVF саме в малому `nprobe`;
- на випадкових даних IVF страждає ще сильніше за HNSW: 10% кластерів дають лише 37%
  сусідів. Кластерів у таких даних немає, k-means ріже простір довільно, і сусіди запиту
  розкидані по багатьох комірках. Як IVF поводиться на справжніх текстах — бонуси 1.6 і 1.7.

### 1.4 IVF+PQ: стиснення пам'яті

```bash
./demo.sh step 1.4
```
```
Exact:  [34751 71214 42199 52875 31791]
IVF+PQ: [60032 36821 37872 74495 30908]

Flat  : 153.6 МБ
IVF+PQ: 3.2 МБ
Стиснення: 48x

Справжній розмір серіалізованого індексу:
  Flat  : 153.6 МБ
  IVF+PQ: 4.8 МБ  (коди + id по 8 байт + центроїди + кодбуки)
  Стиснення: 32x

recall@5 IVF+PQ на 100 запитах (nprobe=16): 0.038

Різні m (100 запитів, nprobe=16, Flat = 153.6 МБ):
  m=16  шматок з 24 чисел → 1 байт     3.2 МБ   recall@5 = 0.016
  m=32  шматок з 12 чисел → 1 байт     4.8 МБ   recall@5 = 0.038
  m=64  шматок з  6 чисел → 1 байт     8.0 МБ   recall@5 = 0.092
  m=96  шматок з  4 чисел → 1 байт    11.2 МБ   recall@5 = 0.158
```

На що дивитися:
- PQ ділить вектор з 384 чисел на `m=32` шматки по 12 і кожен шматок замінює номером
  найближчого «еталонного шматка» з кодбука (256 варіантів = 1 байт при `nbits=8`).
  Було 384 × 4 = 1536 байт на вектор, стало 32 байти;
- формула `n_vectors * pq_m` дає 48x, **справжній індекс — 32x**: до кодів додаються id (8 байт на вектор),
  центроїди IVF і кодбуки. На мільярді векторів це все одно десятки ГБ замість терабайтів;
- `Exact` і `IVF+PQ` — id п'яти найближчих сусідів одного запиту (номери рядків у `base_vectors`).
  **Спільних id немає жодного**, а на 100 запитах recall@5 = 0.04. Дані випадкові: IVF губить сусідів, розкиданих
  по інших кластерах, а стиснені коди втрачають саме ту різницю, за якою відрізняються сусіди;
- **`m` — регулятор між пам'яттю і точністю**: від `m=16` до `m=96` індекс виріс із 3.2 до 11.2 МБ, а recall@5 —
  з 0.016 до 0.158. Що коротший шматок, то точніше його описує один байт. `m` беруть таким, щоб `d` ділилося на нього
  без остачі. Recall низький за будь-якого `m`, бо дані випадкові: на даних, схожих на ембединги, він вищий,
  а ще вищим його робить re-ranking (крок 1.5). Крок триває ~40 с.

FAISS — будівельний блок, а не продакшн-база: у нього немає персистентності «з коробки»,
фільтрації за метаданими та API. Для продакшну беруть Qdrant, Milvus, Weaviate, які всередині
використовують ті самі ідеї.

### 1.5 (бонус) Усі індекси на даних, схожих на ембединги

> **Бонус.** Поглиблює частину 1. Можна пропустити: основна лінія заняття від цього не постраждає.

```bash
./demo.sh step 1.5
```
```
Flat (точний перебір)            recall@10 = 1.000    3.000 мс/запит     153.6 МБ
HNSW M=32 efSearch=16            recall@10 = 0.860    0.029 мс/запит     180.8 МБ
HNSW M=32 efSearch=64            recall@10 = 0.998    0.057 мс/запит     180.8 МБ
IVF nlist=316 nprobe=1           recall@10 = 0.902    0.025 мс/запит     154.9 МБ
IVF nlist=316 nprobe=10          recall@10 = 1.000    0.120 мс/запит     154.9 МБ
IVF+PQ m=32 nprobe=1             recall@10 = 0.241    0.012 мс/запит       4.9 МБ
IVF+PQ m=32 nprobe=10            recall@10 = 0.250    0.034 мс/запит       4.9 МБ
IVF+PQ m=96 nprobe=10            recall@10 = 0.605    0.094 мс/запит      11.3 МБ
IVF+PQ m=32 + rerank x10         recall@10 = 0.815    0.040 мс/запит     158.5 МБ
  (розмір rerank включає оригінальні вектори; у продакшні вони на диску)
```

Дані: 100 000 векторів d=384, кожен — один із 200 центрів «тем» плюс шум, нормалізований. У кроці 1.4
вектори випадкові, тому recall IVF+PQ там значно нижчий (`m=32`: 0.038 проти 0.250 тут). Крім даних, відрізняються
метрика (там recall@5, тут recall@10), `nlist`, `nprobe` і кількість запитів.

На що дивитися:
- **HNSW**: `efSearch=64` дає recall 0.998 приблизно в **50 разів швидше** за перебір. Ціна — пам'ять:
  граф додає 27 МБ до самих векторів;
- **IVF**: вже `nprobe=1` знаходить 90% сусідів, бо тема запиту лежить в одному кластері;
- **IVF+PQ**: у 30 разів менше пам'яті, але recall@10 лише 0.25. Стиснені коди добре знаходять
  правильну хмарку, але погано впорядковують точки всередині неї. Два способи повернути точність:
  більше підвекторів (`m=96`: recall 0.6, пам'ять 11 МБ) або **re-ranking**: PQ відбирає 100
  кандидатів, а точна відстань по оригіналах вибирає з них 10 (recall 0.82);
- загальне правило (HNSW точніший, IVF+PQ найекономніший) підтвердилося. Але PQ на практиці
  зазвичай потребує re-ranking.

### 1.6 (бонус) Що всередині кластерів IVF на справжніх текстах

> **Бонус.** Поглиблює крок 1.3. Можна пропустити: основна лінія заняття від цього не постраждає.

```bash
./demo.sh step 1.6
```
```
20,000 новин, d=384, nlist=141. Рубрики k-means не бачив.

Частка новин, що збіглися з головною рубрикою свого кластера:
  справжні ембединги:  85.2%
  випадкові вектори:   29.1%   (рубрик 4, повна мішанина — трохи більше 25%)

Запит: 'central bank raises interest rates'
  кошик 106: 100 новин, відстань до центроїда 0.54 — Business 97%, World 3%
      · Fed Is Expected to Boost Rates Again WASHINGTON - Federal Reserve policy-ma
      · Update 18: Economists Predict Another Rate Increase Federal Reserve policy-
      · Fed Expected to Boost Rates Again The Federal Reserve, wanting to keep infl
  кошик  74: 185 новин, відстань до центроїда 0.84 — Business 89%, Sci/Tech 6%
  кошик 117: 116 новин, відстань до центроїда 0.87 — Business 75%, World 21%
  → знайдено (nprobe=3): No change to interest rates seen The central bank is likely to keep interest rates at

Запит: 'football team wins the championship final'
  кошик   1: 199 новин, відстань до центроїда 0.82 — Sports 98%, Business 1%
      · Patriots on the lookout for a time-share When it comes to timing, the Patri
      · NFL Today, Week 8 Miami (1-6) at NY Jets (5-1) (9 pm EST). Dolphins got the
      · AFC Powers Meet in NFL's Season Opener FOXBORO, Mass. - Forget last season'
  кошик 128: 193 новин, відстань до центроїда 0.84 — Sports 96%, World 4%
  кошик 119: 133 новин, відстань до центроїда 0.84 — Sports 98%, World 2%
  → знайдено (nprobe=3): Defeat Throws Doubts Into Outlook of Jets With the victory, the Steelers clinched the

Запит: 'new spacecraft sends photos of a planet'
  кошик 115: 106 новин, відстань до центроїда 0.73 — Sci/Tech 96%, Sports 2%
      · Groundbreaking discovery in the cosmos? Object 230 light years ... What mig
      · Scientists: New planets may take longer It may take much longer than scient
      · Scientists: New planets may take longer It may take much longer than scient
  кошик  71:  84 новин, відстань до центроїда 0.82 — Sci/Tech 99%, World 1%
  кошик  79: 189 новин, відстань до центроїда 0.89 — Sci/Tech 98%, World 1%
  → знайдено (nprobe=3): Pinhole Camera to Image New Worlds A University of Colorado study has embarked on dem
```

Дані: 20 000 новин AG News (рубрики World, Sports, Business, Sci/Tech), перші 200 символів кожної,
ембединги `all-MiniLM-L6-v2` (d=384). **Перший запуск** завантажує датасет (34 МБ) і рахує ембединги:
2–3 хвилини на 16 потоках, на слабшій машині довше. Далі вектори беруться з кешу (том `hf-cache`),
і крок триває ~8 с. `./demo.sh down` видаляє й цей кеш.

На що дивитися:
- k-means не бачив рубрик, але **85% новин лежать у кластері, де переважає їхня рубрика**. На випадкових
  векторах 29%, тобто майже мішанина: там кластерам нема чого знаходити;
- кошики вужчі за рубрику: їх 141, а рубрик 4. Найближчий до запиту про ставки — новини про ставки ФРС;
- це й робить IVF: порівняти запит із 141 центроїдом, відкрити 3 кошики, перебрати кілька сотень новин
  замість 20 000;
- «football» потрапив в американський футбол (Steelers, Patriots): AG News — новини переважно зі США.
  Пошук повертає найближче **з того, що є в базі**.

### 1.7 (бонус) Той самий IVF: випадкові вектори проти справжніх ембедингів

> **Бонус.** Пояснює низький recall у кроці 1.3, використовує ембединги з кроку 1.6. Можна пропустити: основна лінія
> заняття від цього не постраждає.

```bash
./demo.sh step 1.7
```
```
n=20,000, d=384, nlist=141, запитів 200

                                           випадкові    новини
відстань до 1-го сусіда                        1.263     0.810
відстань до 100-го сусіда                      1.318     1.139
100-й далі за 1-го на                           4.4%     40.6%
кошиків, де лежать справжні 10 сусідів           9.6       3.3

recall@10                                  випадкові    новини   мс/запит (новини)
nprobe=  1 (0.7% кошиків)                      0.034     0.603   0.010
nprobe=  3 (2.1% кошиків)                      0.080     0.796   0.018
nprobe=  5 (3.5% кошиків)                      0.119     0.856   0.027
nprobe= 10 (7.1% кошиків)                      0.209     0.911   0.041
nprobe= 20 (14.2% кошиків)                     0.331     0.956   0.074
nprobe= 40 (28.4% кошиків)                     0.524     0.980   0.150
nprobe=141 (100.0% кошиків)                    1.000     1.000   0.584
```

На що дивитися:
- розміри й параметри однакові, **різняться лише дані**;
- `nprobe=10` (7% кошиків): recall **0.91 на новинах проти 0.21 на випадкових**. На випадкових навіть 40 кошиків
  дають лише 0.52;
- причина в перших рядках: у випадкових даних 100-й сусід лише на 4% далі за першого, а на новинах на 41%. Тому
  10 справжніх сусідів випадкового запиту розкидані по ~10 кошиках, а сусіди новини — по 3;
- при `nprobe=1` на новинах лише 0.60, а на синтетичних хмарках кроку 1.5 було 0.90. Справжні теми перетинаються,
  частина сусідів лежить за межею кошика. Тому `nprobe` підбирають **на своїх даних**.

---

## Частина 2. Chunking: як нарізати документи

Хороша модель і ідеальний індекс не врятують RAG, якщо документи нарізані погано: у чанк
потрапляють пів думки, а друга половина в іншому чанку.

### 2.1 Fixed-size: RecursiveCharacterTextSplitter

```bash
./demo.sh step 2.1
```
```
Довжина тексту: 498 символів, чанків: 3
Довжини рядків: [84, 90, 82, 91, 85, 61]

--- Chunk 1 (175 chars) ---
Large language models have transformed natural language processing. They are trained
on vast corpora of text and can perform tasks ranging from translation to code generation.
--- Chunk 2 (174 chars) ---
BERT introduced bidirectional context modelling, while GPT-style models use causal
(left-to-right) attention. The scaling laws suggest that larger models trained on more data
--- Chunk 3 (147 chars) ---
tend to perform better across benchmarks. However, inference costs scale accordingly,
making efficient deployment a critical engineering challenge.

Рядки, overlap=50: чанків 3, перекриття на межах:
  1→2:  0 символів «»
  2→3:  0 символів «»

Рядки, overlap=100: чанків 5, перекриття на межах:
  1→2: 90 символів «on vast corpora of text and can perform tasks ranging from translation to code generation.»
  2→3: 82 символів «BERT introduced bidirectional context modelling, while GPT-style models use causal»
  3→4: 91 символів «(left-to-right) attention. The scaling laws suggest that larger models trained on more data»
  4→5: 85 символів «tend to perform better across benchmarks. However, inference costs scale accordingly,»

Слова, overlap=50: чанків 4, перекриття на межах:
  1→2: 47 символів «translation to code generation. BERT introduced»
  2→3: 42 символів «laws suggest that larger models trained on»
  3→4: 43 символів «efficient deployment a critical engineering»
```

`separators=["\n\n", "\n", ". ", " ", ""]` — це ієрархія розділювачів. Сплітер спершу пробує
різати за абзацами, потім за рядками, реченнями, словами і, нарешті, за символами.

На що дивитися:
- абзаців у тексті немає, тому сплітер ріже **за рядками** (`\n`) і склеює їх у чанки до 200
  символів. Рядки в тексті перенесені посеред речень, і межа чанків 2 і 3 рве речення «larger
  models trained on more data / tend to perform better»;
- **головне правило overlap:** у наступний чанк переносяться лише **цілі шматки** останнього розрізу, які разом
  не довші за `chunk_overlap`. Це верхня межа, а не «рівно стільки символів»;

| Нарізка | Шматок | Чи влазить у overlap | Перекриття |
| --- | --- | --- | --- |
| рядки, `overlap=50` | рядок, 61–91 символ | ні | **0** |
| рядки, `overlap=100` | рядок, 61–91 символ | так, один | 82–91 |
| слова, `overlap=50` | слово, кілька символів | так, кілька слів | 42–47 |

- перекриття має ціну: з `overlap=100` чанків стало 5 замість 3, а тексту зберігається в 1.7 раза більше. На практиці беруть
  10–20% від `chunk_size` і перевіряють, що шматки в нього влазять.

### 2.2 Semantic chunking

```bash
./demo.sh step 2.2
```
```
Косинусна схожість сусідніх речень:
  1↔2: 0.355
  2↔3: 0.501
  3↔4: 0.411
  4↔5: 0.522

threshold=0.6:

[Chunk 1]
This is an example text to test semantic chunking. Each sentence will be evaluated for similarity with its neighbors.

[Chunk 2]
If the similarity is low, a new chunk begins. This way, long texts can be divided into meaningful segments.

[Chunk 3]
Semantic chunking is useful for summarization and topic analysis.

threshold=0.99: чанків 3

threshold=0.1: чанків 1

min_chunk_size=0, threshold=0.99: чанків 5

Дві теми в одному тексті — Kafka і кава. Схожість сусідніх речень:
  1↔2: 0.384
  2↔3: 0.340
  3↔4: -0.095
  4↔5: 0.086
  5↔6: 0.179
[Chunk 1] Apache Kafka stores events in partitioned, replicated logs. Producers append messages to topic partitions. Consumers read partitions in order and track their offsets.
[Chunk 2] Brewing espresso requires finely ground coffee beans.
[Chunk 3] The water should be around ninety degrees. A good shot takes about twenty-five seconds.
```

Алгоритм: розбити текст на речення, порахувати ембединг кожного, і там, де схожість двох сусідніх
речень падає нижче порогу `threshold`, почати новий чанк. Додаткова умова: поточний чанк має бути
не коротшим за `min_chunk_size` символів.

На що дивитися:
- у першому тексті **всі** пари сусідів нижчі за 0.6, але чанків 3, а не 5. Короткий чанк
  (< 50 символів) не закривається, а «приклеює» наступне речення;
- `threshold=0.99` дає **3** чанки, а не «кожне речення окремо», саме через `min_chunk_size`.
  Лише з `min_chunk_size=0` виходить 5 чанків по одному реченню: надмірне розбиття, контекст
  втрачається;
- `threshold=0.1` дає один чанк на весь текст, і сенс нарізки зникає;
- на тексті з двома темами межа видна в числах: між реченнями про Kafka 0.34–0.38, на межі Kafka →
  кава **−0.095**. Перший чанк зібрав рівно три речення про Kafka. Розподіл частини про каву на два
  чанки (0.086 < 0.3) показує, що поріг треба підбирати під модель і тексти.

### 2.3 (бонус) Parent-child chunking

> **Бонус.** Поглиблює частину 2. Можна пропустити: основна лінія заняття від цього не постраждає.

```bash
./demo.sh step 2.3
```
```
Батьківських чанків: 3 (по 531, 532, 504 символів)
Дочірніх чанків:     16 (у середньому 97 символів)

Запит: 'What happens to a slow follower replica?'
  найкраща дитина [0.737]: «If a follower falls behind for longer than replica.lag.time.max.ms, the leader removes it from the ISR.»
  → у LLM ідуть символи батька (531) #0: «Replication. Each Kafka partition has one leader and several follower ...»
  для порівняння: схожість запиту з самими батьками: #0 0.466, #1 0.393, #2 0.186

Запит: 'How do I delete a key in a compacted topic?'
  найкраща дитина [0.551]: «Tombstone records with a null value delete a key during compaction.»
  → у LLM ідуть символи батька (504) #2: «Retention. Kafka keeps records for a configured time or size, regardle...»
  для порівняння: схожість запиту з самими батьками: #0 0.110, #1 0.022, #2 0.357
```

На що дивитися:
- маленька дитина схожа на запит **сильніше** (0.74), ніж увесь батьківський розділ (0.47):
  в ембединг великого чанка «домішуються» сторонні речення, і він розмивається;
- знайшовши дитину, ми віддаємо в LLM батька: там є і відповідь, і контекст навколо неї
  (що таке ISR, навіщо `acks=all`);
- у продакшні типово діти по 200–300 токенів для пошуку і батьки по 1000–1500 токенів для LLM.

| Стратегія | Плюси | Мінуси | Коли використовувати |
| --- | --- | --- | --- |
| Fixed-size | Просто, передбачувано | Рве зміст на межах | Прототип, старт |
| Semantic | Враховує зміст | Потрібна модель, повільніше | Статті, документи |
| Parent-child | Точний пошук + контекст | Складніше, більше зберігання | RAG у продакшні |

---

## Частина 3. Гібридний пошук: BM25 + RRF + Qdrant

### 3.1 BM25: точні слова і числа

```bash
./demo.sh step 3.1
```
```
Запит: 'Kafka 3.7 replication improvements'

BM25 Rankings:
1. [3.558] Kafka 3.7 introduced improvements to replication and partition as...
2. [0.347] Apache Kafka is a distributed event streaming platform....
3. [0.000] BM25 is a probabilistic ranking algorithm used in information ret...

Усі BM25-скори: [0.0, 0.347, 0.0, 0.0, 3.558]
Токени запиту: ['kafka', '3.7', 'replication', 'improvements']
```

На що дивитися:
- документ про Kafka 3.7 з великим відривом перший: у ньому є чотири слова із запиту. Для BM25
  `3.7` — просто окремий токен, і `3.6` з ним не збігається;
- документи без жодного спільного слова отримують **рівно 0**. BM25 «не бачить» синонімів:
  запит «message broker» не знайде документ про Kafka. Це сліпа пляма лексичного пошуку, а
  сліпа пляма векторного — точні збіги чисел і назв;
- токенізація тут найпростіша (`lower().split()`), тому `assignment.` з крапкою — інший токен,
  ніж `assignment`.

### 3.2 RRF вручну

```bash
./demo.sh step 3.2
```
```
Запит: 'Kafka changelog version 3.7'

Vector Scores: [0.38774186 0.7546501  0.80420744 0.46145523 0.6944865 ]
BM25 Scores: [0.23634525 0.22452799 1.44314132 0.23634525 1.74696054]

=== Тільки векторний пошук ===
  [0.804] The changelog for Apache Kafka 3.7 includes bug fixes and new fea...
  [0.755] Kafka 3.6 release notes detail various improvements and fixes....
  [0.694] Kafka version 3.7 documentation provides detailed upgrade instruc...

=== Тільки BM25 ===
  [1.747] Kafka version 3.7 documentation provides detailed upgrade instruc...
  [1.443] The changelog for Apache Kafka 3.7 includes bug fixes and new fea...
  [0.236] Introduction to distributed messaging systems and Kafka basics....

=== Гібридний RRF ===
  [RRF=0.0325] The changelog for Apache Kafka 3.7 includes bug fixes and new fea...
  [RRF=0.0323] Kafka version 3.7 documentation provides detailed upgrade instruc...
  [RRF=0.0315] Kafka 3.6 release notes detail various improvements and fixes....

Розклад RRF (k=60): doc | ранг vec | ранг bm25 | 1/(60+r) + 1/(60+r)
  doc2 | 1 | 2 | 1/61 + 1/62 = 0.0325   The changelog for Apache Kafka 3.7 inclu
  doc4 | 3 | 1 | 1/63 + 1/61 = 0.0323   Kafka version 3.7 documentation provides
  doc1 | 2 | 5 | 1/62 + 1/65 = 0.0315   Kafka 3.6 release notes detail various i
  doc3 | 4 | 3 | 1/64 + 1/63 = 0.0315   Introduction to distributed messaging sy
  doc0 | 5 | 4 | 1/65 + 1/64 = 0.0310   Apache Kafka is a distributed event stre

Діапазони скорів: cosine 0.39…0.80, BM25 0.22…1.75
Зважена сума 0.5*vec + 0.5*bm25 без нормалізації — топ-3:
  [1.221] (vec 0.694, bm25 1.747) Kafka version 3.7 documentation provides detailed 
  [1.124] (vec 0.804, bm25 1.443) The changelog for Apache Kafka 3.7 includes bug fi
  [0.490] (vec 0.755, bm25 0.225) Kafka 3.6 release notes detail various improvement
```

RRF (Reciprocal Rank Fusion) ігнорує самі скори і бере лише позиції. Документ на позиції `r`
(від 1) у кожному списку отримує `1 / (60 + r)`, внески складаються.

На що дивитися:
- **векторний пошук поставив Kafka 3.6 на друге місце**, вище за документацію 3.7. Для моделі
  «release notes» і «changelog» — майже синоніми, а різницю між `3.6` і `3.7` вона не помічає;
- BM25 навпаки: обидва документи про 3.7 угорі, 3.6 лише п'ятий;
- RRF підняв обидва документи про 3.7 на перші два місця, бо кожен високо в **обох** списках.
  3.6 опустився на третє: у векторному він другий, у BM25 останній;
- у розкладі видно, як мало відрізняються RRF-скори (0.0325 проти 0.0323). Константа 60
  згладжує різницю між позиціями. Для порядку важить сума рангів, а не відрив;
- зважена сума без нормалізації теж підняла 3.7 угору, але **з інших причин**: BM25 у цьому
  прикладі має шкалу до 1.75, а косинус до 0.8, тому BM25 переважує. На іншому корпусі шкала
  BM25 буде до 20, і він задавить вектори повністю. Ваги довелося б підбирати під кожну модель і
  корпус, а RRF налаштування не потребує.

### 3.3 Гібридний пошук у Qdrant

```bash
./demo.sh step 3.3
```
```
=== Запит: 'Kafka 3.7 replication improvements', sparse без IDF ===

Тільки dense (cosine):
  id=1 Score: 0.7792 | Kafka 3.6 release notes detail various improvements and fixes.
  id=2 Score: 0.6698 | The changelog for Apache Kafka 3.7 includes bug fixes and new features.
  id=4 Score: 0.6531 | Kafka version 3.7 documentation provides detailed upgrade instructions.

Тільки sparse (спільні слова):
  id=1 Score: 2.0000 | Kafka 3.6 release notes detail various improvements and fixes.
  id=2 Score: 2.0000 | The changelog for Apache Kafka 3.7 includes bug fixes and new features.
  id=4 Score: 2.0000 | Kafka version 3.7 documentation provides detailed upgrade instructions.

Гібрид (RRF):
  id=4 Score: 0.7500 | Kafka version 3.7 documentation provides detailed upgrade instructions.
  id=1 Score: 0.7500 | Kafka 3.6 release notes detail various improvements and fixes.
  id=2 Score: 0.6667 | The changelog for Apache Kafka 3.7 includes bug fixes and new features.

=== Запит: 'Kafka 3.7 replication improvements', sparse з IDF ===

Тільки sparse:
  id=1 Score: 1.4733 | Kafka 3.6 release notes detail various improvements and fixes.
  id=2 Score: 0.9625 | The changelog for Apache Kafka 3.7 includes bug fixes and new features.
  id=4 Score: 0.9625 | Kafka version 3.7 documentation provides detailed upgrade instructions.

Гібрид (RRF):
  id=1 Score: 1.0000 | Kafka 3.6 release notes detail various improvements and fixes.
  id=2 Score: 0.5833 | The changelog for Apache Kafka 3.7 includes bug fixes and new features.
  id=4 Score: 0.5833 | Kafka version 3.7 documentation provides detailed upgrade instructions.

=== Запит: 'Kafka changelog version 3.7', sparse з IDF ===

Тільки sparse:
  id=2 Score: 2.3488 | The changelog for Apache Kafka 3.7 includes bug fixes and new features.
  id=4 Score: 2.3488 | Kafka version 3.7 documentation provides detailed upgrade instructions.
  id=0 Score: 0.0870 | Apache Kafka is a distributed event streaming platform.

Гібрид (RRF):
  id=2 Score: 1.0000 | The changelog for Apache Kafka 3.7 includes bug fixes and new features.
  id=4 Score: 0.5833 | Kafka version 3.7 documentation provides detailed upgrade instructions.
  id=1 Score: 0.5833 | Kafka 3.6 release notes detail various improvements and fixes.
```

Одна колекція, у кожної точки три вектори: `dense` (ембединг, cosine) і два sparse (слова документа):
`sparse` та `sparse_idf`. Самі sparse-вектори однакові, різниця лише в тому, що `sparse_idf` має
`Modifier.IDF`. `prefetch` запускає два пошуки, dense і один зі sparse, а `FusionQuery(fusion=Fusion.RRF)`
об'єднує їх на сервері. Писати RRF вручну не потрібно.

На що дивитися:
- **на першому запиті dense і sparse з IDF ставлять Kafka 3.6 (id=1) першою.** Це не помилка Qdrant, а наслідок прикладу: у корпусі
  цього кроку немає документа «Kafka 3.7 … replication» (він був у корпусі 3.1), а слово
  `improvements` із запиту є лише в документі про 3.6;
- **дослід 1, sparse без IDF:** `text_to_sparse` дає кожному слову вагу 1.0, тому три документи з двома
  спільними словами мають однаковий скор 2.0. Порядок рівних у Qdrant довільний, і **від запуску до
  запуску гібридний топ змінюється**: першим буває id=1, id=2 або id=4. Запустіть скрипт кілька разів і порівняйте;
- **скори RRF у Qdrant інші, ніж у 3.2**: 1.0, 0.58… замість 0.03. Qdrant рахує `1 / (2 + rank)`
  з rank від 0, тобто константа k = 2, а не 60. Абсолютні числа з ручним RRF не порівнюйте.
  Константа налаштовується з Qdrant 1.16, у демо 1.15;
- **дослід 2, sparse з IDF:** Qdrant сам рахує IDF по колекції, і рідкісні слова важать більше, ніж
  `kafka`, яке є в усіх документах. На першому запиті 3.6 стає першим уже і в sparse: `improvements` є в
  одному документі й отримує найбільшу вагу. Тобто результат чесний;
- на запиті з кроку 3.2 (`Kafka changelog version 3.7`) обидва документи про 3.7 угорі sparse, і гібрид
  ставить changelog 3.7 першим. У id=2 і id=4 однаковий sparse-скор 2.3488, тож у списку sparse вони
  від запуску до запуску міняються місцями;
- `text_to_sparse` — заглушка для показу механіки. У продакшні sparse-вектори дає SPLADE або
  BM25-енкодер разом з `Modifier.IDF`, див. бонус 3.4.

### 3.4 (бонус) Гібридний пошук, де BM25 рахує Qdrant

> **Бонус.** Продовжує крок 3.3. Можна пропустити: основна лінія заняття від цього не постраждає.

```bash
./demo.sh step 3.4
```
```
Запит: 'Kafka 3.7 replication improvements'
  id=1 Score: 1.0000 | Kafka 3.6 release notes detail various improvements and fixes.
  id=2 Score: 0.5833 | The changelog for Apache Kafka 3.7 includes bug fixes and new features.
  id=4 Score: 0.5833 | Kafka version 3.7 documentation provides detailed upgrade instructions.

Запит: 'Kafka changelog version 3.7'
  id=2 Score: 0.8333 | The changelog for Apache Kafka 3.7 includes bug fixes and new features.
  id=4 Score: 0.7500 | Kafka version 3.7 documentation provides detailed upgrade instructions.
  id=1 Score: 0.5833 | Kafka 3.6 release notes detail various improvements and fixes.
```

Замість sparse-вектора передаємо текст: `Document(text=..., model="qdrant/bm25")`. Токени, ваги BM25, IDF
і RRF рахує Qdrant. На клієнті лишається тільки dense-модель: Qdrant у Docker власної моделі ембедингів не має.

На що дивитися:
- у коді немає власних функцій для слів і ваг: номери слів теж призначає сервер;
- `cloud_inference=True` не означає, що дані йдуть у хмару. Це вказівка клієнту не рахувати `Document`
  самому, а надіслати текст на той Qdrant, до якого він підключений;
- на першому запиті id=2 і id=4 мають однаковий RRF-скор, тому між запусками міняються місцями;
- токенізатор `qdrant/bm25` ділить `3.7` на `3` і `7` (у кроці 3.1 це був один токен). Тому запит `3.7`
  знаходить і документ про 3.6, але з нижчим скором.

---

## Що забрати із заняття

1. Точний перебір дає recall 1.0, але на мільярді векторів це хвилини на запит і терабайти RAM (1.1).
2. ANN-індекс міняє частину recall на швидкість, а параметр пошуку (`efSearch`, `nprobe`) — це
   регулятор між ними, який змінюють без перебудови (1.2, 1.3).
3. IVF+PQ міняє точність ще й на пам'ять. Повертають її re-ranking або більше підвекторів (1.4, 1.5).
4. Recall залежить від **даних**: на випадкових векторах і на кластерах той самий індекс поводиться
   по-різному. Міряйте на своїх ембедингах (1.2 проти 1.5, випадкові проти новин у 1.7).
5. Індекс не виправить погану нарізку: `chunk_overlap` може дати 0 символів, а поріг semantic
   chunking підбирають під модель і тексти. Дивіться на самі чанки (2.1–2.3).
6. Вектори плутають 3.6 і 3.7, BM25 не бачить синонімів. Гібрид закриває обидві сліпі плями (3.1, 3.2).
7. RRF порівнює позиції, а не скори, тому не потребує нормалізації. Але якість гібриду не вища за
   якість його списків: sparse-заглушка без ваг дає випадковий порядок (3.3).

Найчастіша помилка на практиці — крутити параметри індексу, не подивившись на чанки й не вимірявши recall.

## Підсумкові запитання

1. У вас мільярд векторів, обмежена RAM, recall можна трохи пожертвувати. Який індекс
   обираєте і чому?
2. Ваш RAG повертає нерелевантний контекст навіть при хорошому пошуку. З чого почнете діагностику?
3. Користувач шукає `"Kafka 3.7 changelog"`. Векторний пошук повернув документи про Kafka 3.6.
   Як це виправити без заміни моделі?

## Довідкова картка

| Що зробити | Команда |
| --- | --- |
| HNSW-індекс | `faiss.IndexHNSWFlat(dim, hnsw_M)` |
| IVF-індекс | `faiss.IndexIVFFlat(quantizer, dim, nlist)` |
| IVF+PQ | `faiss.IndexIVFPQ(quantizer, dim, nlist, pq_m, nbits)` |
| Навчити IVF/PQ | `index.train(xb)` перед `add` |
| Точність HNSW | `index.hnsw.efSearch = 64` |
| Точність IVF | `index.nprobe = 30` |
| Re-ranking для PQ | `faiss.IndexRefineFlat(base)` + `k_factor` |
| Розмір індексу | `faiss.serialize_index(index).nbytes` |
| Fixed-size chunking | `RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=50)` |
| Semantic chunking | `model.encode(sentences)` + поріг косинусної схожості |
| BM25 | `BM25Okapi(tokenized_corpus).get_scores(query.split())` |
| RRF вручну | `1 / (60 + place)` по кожному списку, `place` від 1 |
| Qdrant: гібридний запит | `prefetch=[Prefetch(...), Prefetch(...)]` + `FusionQuery(fusion=Fusion.RRF)` |
| Qdrant: sparse з IDF | `SparseVectorParams(modifier=Modifier.IDF)` |
| Qdrant: BM25 на сервері | `Document(text=..., model="qdrant/bm25")` + `cloud_inference=True` |

## Завершення

```bash
./demo.sh down     # зупинити контейнери й видалити томи (Qdrant, venv, кеш моделі)
```

Після `down` наступний `up` знову встановлюватиме бібліотеки 3–5 хвилин. Якщо плануєте
повернутися до демо, зупиняйте без видалення: `docker compose stop`.
