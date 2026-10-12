"""
Эксперимент с размером фрагментов.
Разбиваем 5 «длинных» документов (или весь корпус) на чанки двух размеров
и сравниваем метрики на одном и том же наборе запросов.
"""

import json

import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer

from config import (
    QUERIES_PATH, RESULTS, MODEL_NAME, QUERY_PREFIX, PASSAGE_PREFIX, TOP_K,
)
from evaluate import mrr_for_query, precision_at_k, recall_at_k


LONG_DOCS = [
    {
        "id": "L01",
        "text": (
            "Регламент реагирования на инциденты информационной безопасности. "
            "При обнаружении инцидента дежурный аналитик SOC фиксирует событие в системе "
            "учёта и присваивает ему категорию по уровню критичности. Для критических "
            "инцидентов срок реакции не превышает одного часа, для высоких — четырёх "
            "часов, для средних — одного рабочего дня. По каждому инциденту формируется "
            "отчёт, содержащий описание причины, перечень затронутых активов, принятые "
            "меры и рекомендации по предотвращению повторения. Владелец актива обязан "
            "участвовать в разборе инцидента и подтвердить устранение причины. "
            "Результаты разбора доводятся до сведения руководителей подразделений."
        ),
        "category": "инциденты",
    },
    {
        "id": "L02",
        "text": (
            "Политика управления паролями и аутентификацией. Пароль пользователя должен "
            "содержать не менее двенадцати символов, включая буквы разного регистра, "
            "цифры и специальные знаки. Запрещается использовать один и тот же пароль на "
            "разных ресурсах, а также хранить пароли в открытом виде и передавать их по "
            "незащищённым каналам. Многофакторная аутентификация обязательна для всех "
            "внешних подключений и для привилегированных учётных записей. Срок действия "
            "пароля — 180 дней, после чего пользователь обязан его сменить. При "
            "компрометации учётной записи администратор немедленно блокирует её и "
            "инициирует сброс пароля, а пользователь обязан сообщить об инциденте в "
            "службу информационной безопасности."
        ),
        "category": "пароли",
    },
    {
        "id": "L03",
        "text": (
            "Правила резервного копирования и восстановления данных. Полное резервное "
            "копирование критичных систем выполняется еженедельно, инкрементальное — "
            "ежедневно. Резервные копии хранятся отдельно от производственной "
            "инфраструктуры, желательно в неизменяемом виде, чтобы исключить их "
            "шифрование вредоносным программным обеспечением. Не реже одного раза в "
            "квартал проводится проверка восстановления из резервной копии на тестовой "
            "площадке. Результаты проверки оформляются актом. Ответственный за систему "
            "обязан контролировать срок хранения резервных копий и своевременно "
            "утилизировать устаревшие данные."
        ),
        "category": "резервное копирование",
    },
    {
        "id": "L04",
        "text": (
            "Политика защиты от фишинга и социальной инженерии. Сотрудники обязаны "
            "проявлять бдительность при получении электронных писем от неизвестных "
            "отправителей, не открывать вложения и не переходить по ссылкам. При "
            "получении подозрительного сообщения его следует переслать в специальный "
            "ящик службы информационной безопасности. Служба ИБ регулярно проводит "
            "учебные рассылки для проверки реакции сотрудников. Результаты учебных "
            "рассылок используются для планирования дополнительного обучения. "
            "Повторные нарушения требований могут повлечь дисциплинарную "
            "ответственность."
        ),
        "category": "фишинг",
    },
    {
        "id": "L05",
        "text": (
            "Требования к защите мобильных устройств и удалённой работы. Все "
            "портативные устройства, содержащие корпоративные данные, должны иметь "
            "включённое шифрование диска и блокировку экрана по PIN-коду или биометрии. "
            "Для удалённого подключения к корпоративной сети используется только "
            "защищённый VPN-канал с многофакторной аутентификацией. При утере или краже "
            "устройства сотрудник обязан немедленно сообщить в службу информационной "
            "безопасности; администратор удалённо блокирует устройство и отзывает "
            "токены доступа. Использование личных устройств в рабочих целях допускается "
            "только после прохождения проверки на соответствие корпоративным "
            "требованиям безопасности."
        ),
        "category": "мобильные устройства",
    },
]

# Эталонные запросы к длинным документам
QUERIES = [
    {"id": "LQ1", "query": "срок реакции на критический инцидент", "relevant": ["L01"]},
    {"id": "LQ2", "query": "требования к составу пароля", "relevant": ["L02"]},
    {"id": "LQ3", "query": "как часто проверять восстановление из бэкапа", "relevant": ["L03"]},
    {"id": "LQ4", "query": "что делать с подозрительным письмом", "relevant": ["L04"]},
    {"id": "LQ5", "query": "защита ноутбука при потере", "relevant": ["L05"]},
]


def chunk_text(text, size, overlap):
    """Разбить текст на фрагменты длиной size символов с перекрытием overlap."""
    chunks = []
    step = max(1, size - overlap)
    for start in range(0, len(text), step):
        piece = text[start:start + size].strip()
        if piece:
            chunks.append(piece)
        if start + size >= len(text):
            break
    return chunks


def build_chunked_corpus(long_docs, size, overlap):
    chunks = []
    for doc in long_docs:
        for i, piece in enumerate(chunk_text(doc["text"], size, overlap)):
            chunks.append({
                "id": f"{doc['id']}_c{i}",
                "doc_id": doc["id"],
                "text": piece,
                "category": doc["category"],
            })
    return chunks


def run_scheme(model, long_docs, queries, size, overlap, k=5):
    chunks = build_chunked_corpus(long_docs, size, overlap)
    texts = [PASSAGE_PREFIX + c["text"] for c in chunks]
    vecs = model.encode(texts, normalize_embeddings=True,
                        convert_to_numpy=True, show_progress_bar=False)

    results = []
    for q in queries:
        qv = model.encode([QUERY_PREFIX + q["query"]],
                          normalize_embeddings=True, convert_to_numpy=True)[0]
        scores = vecs @ qv
        order = np.argsort(scores)[::-1][:k]

        retrieved_doc_ids = [chunks[i]["doc_id"] for i in order]
        # Хит, если на верхних позициях встречается нужный документ
        hits = [rid for rid in retrieved_doc_ids if rid in q["relevant"]]
        results.append({
            "query_id": q["id"],
            "chunk_size": size,
            "overlap": overlap,
            "n_chunks": len(chunks),
            "retrieved_doc_ids": retrieved_doc_ids,
            "precision_at_k": precision_at_k(hits, k),
            "recall_at_k": recall_at_k(hits, q["relevant"]),
            "mrr": mrr_for_query(retrieved_doc_ids, q["relevant"]),
        })
    return results


def main():
    model = SentenceTransformer(MODEL_NAME, device="cpu")
    all_results = []

    for size, overlap in [(250, 50), (800, 100)]:
        print(f"\nСхема: размер={size}, перекрытие={overlap}")
        res = run_scheme(model, LONG_DOCS, QUERIES, size, overlap)
        all_results.extend(res)

    df = pd.DataFrame(all_results)
    df.to_csv(RESULTS / "chunks_experiment.csv", index=False, encoding="utf-8")

    # Сводка
    summary = (df.groupby(["chunk_size", "overlap"])
                 .agg(n_chunks=("n_chunks", "first"),
                      precision_at_k=("precision_at_k", "mean"),
                      recall_at_k=("recall_at_k", "mean"),
                      mrr=("mrr", "mean"))
                 .reset_index())
    summary.to_json(RESULTS / "chunks_experiment.json",
                    orient="records", force_ascii=False, indent=2)
    print("\n=== Сводка по схемам ===")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()