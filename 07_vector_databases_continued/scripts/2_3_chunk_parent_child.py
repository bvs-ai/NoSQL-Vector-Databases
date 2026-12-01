# Крок 2.3. (бонус) Parent-child chunking: шукаємо по маленьких чанках, у LLM віддаємо великий батьківський.
"""Текст ріжемо двічі: батьки до 600 символів, діти до 150. Пам'ятаємо, хто чий батько.
Шукаємо схожу дитину, а повертаємо її батька.

Запуск:    ./demo.sh step 2.3
Очікуємо:  дитина схожа на запит сильніше, ніж її батько.
"""
import numpy as np
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer

doc = """Replication. Each Kafka partition has one leader and several follower replicas. Followers fetch records from the leader and stay in the in-sync replica set while they keep up. If a follower falls behind for longer than replica.lag.time.max.ms, the leader removes it from the ISR. A write with acks=all is acknowledged only after every replica in the ISR has it. This is how Kafka avoids losing acknowledged data when a broker fails. Setting min.insync.replicas to 2 makes the producer fail fast instead of writing to a single copy.

Consumers. Consumers in one group split the partitions of a topic between them. Each partition is read by exactly one consumer of the group, so parallelism is limited by the partition count. Consumers commit offsets to the internal topic __consumer_offsets. After a restart a consumer continues from the last committed offset. When a consumer joins or leaves, the group coordinator triggers a rebalance and partitions move between members. Cooperative rebalancing in recent versions moves only the partitions that must change owner.

Retention. Kafka keeps records for a configured time or size, regardless of whether they were consumed. retention.ms sets the time limit and retention.bytes the size limit per partition. Old segments are deleted as a whole, not record by record. Log compaction is an alternative policy: Kafka keeps only the latest record for every key. Compacted topics are used for changelogs and for restoring state of stream processing applications. Tombstone records with a null value delete a key during compaction."""

# 1. Ріжемо: текст → батьки → діти
parent_splitter = RecursiveCharacterTextSplitter(
    chunk_size=600, chunk_overlap=0, separators=["\n\n", ". ", " "], keep_separator="end")
child_splitter = RecursiveCharacterTextSplitter(
    chunk_size=150, chunk_overlap=30, separators=[". ", " "], keep_separator="end")

parents = parent_splitter.split_text(doc)
children = []
parent_of = []      # parent_of[i] — номер батька для children[i]
for parent_id, parent in enumerate(parents):
    for child in child_splitter.split_text(parent):
        children.append(child)
        parent_of.append(parent_id)

parent_sizes = ", ".join(str(len(parent)) for parent in parents)
average_child = np.mean([len(child) for child in children])
print(f"Батьківських чанків: {len(parents)} (по {parent_sizes} символів)")
print(f"Дочірніх чанків:     {len(children)} (у середньому {average_child:.0f} символів)\n")

# 2. Ембединги. У справжній системі в базі лежать лише діти; батьки тут для порівняння.
model = SentenceTransformer("all-MiniLM-L6-v2")
child_vectors = model.encode(children, normalize_embeddings=True)
parent_vectors = model.encode(parents, normalize_embeddings=True)

# 3. Пошук: знаходимо дитину, віддаємо батька
for query in [
    "What happens to a slow follower replica?",
    "How do I delete a key in a compacted topic?",
]:
    query_vector = model.encode([query], normalize_embeddings=True)[0]
    child_scores = child_vectors @ query_vector      # косинус запиту з кожною дитиною
    best_child = np.argmax(child_scores)             # номер найсхожішої дитини
    parent_id = parent_of[best_child]
    parent = parents[parent_id]

    print(f"Запит: '{query}'")
    print(f"  найкраща дитина [{child_scores[best_child]:.3f}]: «{children[best_child]}»")
    print(f"  → у LLM ідуть символи батька ({len(parent)}) #{parent_id}: «{parent[:70]}...»")

    parent_scores = parent_vectors @ query_vector
    scores_text = ", ".join(f"#{number} {score:.3f}" for number, score in enumerate(parent_scores))
    print(f"  для порівняння: схожість запиту з самими батьками: {scores_text}\n")
