"""
Шаблоны: системная инструкция + сборка контекста.
"""

REFUSAL_PHRASE = "В предоставленных источниках недостаточно информации"

SYSTEM_PROMPT = (
    "Ты отвечаешь по базе знаний организации.\n"
    "Используй ТОЛЬКО факты из блока CONTEXT.\n"
    "После каждого существенного утверждения указывай источник вида [S1], [S2].\n"
    f"Если данных для уверенного ответа нет, напиши ровно одну фразу: "
    f"«{REFUSAL_PHRASE}».\n"
    "Не придумывай документы, страницы, ссылки и факты."
)

def build_context(results):
    """Упаковать найденные фрагменты в однозначный текстовый блок."""
    if not results:
        return "(пусто)"
    blocks = []
    for i, item in enumerate(results, start=1):
        header = f"[S{i}] source={item['source']} id={item['chunk_id']}"
        if item.get("section"):
            header += f" section={item['section']}"
        blocks.append(f"{header}\n{item['text']}")
    return "\n\n".join(blocks)


def build_user_message(question, context):
    return (
        f"CONTEXT:\n{context}\n\n"
        f"QUESTION:\n{question}"
    )