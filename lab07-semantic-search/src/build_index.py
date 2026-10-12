"""
RAG-система. Полный конвейер. Только интерактивный режим.

Запуск:
    python src/rag.py

Открывается приглашение ">". Вводите вопрос — получаете ответ.

Команды внутри режима:
    :help                 — эта справка
    :k N                  — установить top-k (например, :k 6)
    :role all|security    — установить роль пользователя
    :save on|off          — автосохранение в results/runs.jsonl
    :show                 — показать текущие параметры
    :q                    — выход

Функция rag_answer(...) используется также в evaluate.py.
"""

import json
import time
from pathlib import Path

from config import RUNS_PATH, TOP_K, USER_ROLE
from retrieve import retrieve
from prompt import SYSTEM_PROMPT, build_context, build_user_message
from llm import chat, backend_info


# ---------------------------------------------------------------
# Основная функция RAG (используется в evaluate.py)
# ---------------------------------------------------------------

def rag_answer(question, k=TOP_K, role=None):
    t0 = time.perf_counter()

    retrieved = retrieve(question, k=k, role=role)
    context = build_context(retrieved)
    user_msg = build_user_message(question, context)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_msg},
    ]
    answer = chat(messages)

    dt = time.perf_counter() - t0
    return {
        "question": question,
        "role": role or USER_ROLE,
        "k": k,
        "retrieved": retrieved,
        "context": context,
        "answer": answer,
        "elapsed_s": round(dt, 3),
        "backend": backend_info(),
    }


# ---------------------------------------------------------------
# Печать и сохранение
# ---------------------------------------------------------------

def print_result(result):
    print(f"\nВопрос: {result['question']}")
    print(f"Роль:   {result['role']}, k={result['k']}, "
          f"backend={result['backend']['backend']} "
          f"({result['backend']['model']})")
    print(f"\nНайдено {len(result['retrieved'])} фрагментов:")
    for i, r in enumerate(result["retrieved"], 1):
        print(f"  [S{i}] score={r['score']:.3f}  {r['chunk_id']}  "
              f"[{r['access_group']}]  {r['text'][:80]}...")
    print(f"\nОтвет:\n{result['answer']}")
    print(f"\nВремя: {result['elapsed_s']} с")


def append_run(result):
    Path(RUNS_PATH).parent.mkdir(parents=True, exist_ok=True)
    with open(RUNS_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(result, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------
# Интерактивный режим
# ---------------------------------------------------------------

HELP_TEXT = """
Команды:
  :help                 — эта справка
  :k N                  — установить top-k (например, :k 6)
  :role all|security    — установить роль пользователя
  :save on|off          — автосохранение в results/runs.jsonl
  :show                 — показать текущие параметры
  :q                    — выход

Просто введите вопрос и нажмите Enter.
"""


def interactive_mode(initial_k=TOP_K, initial_role=USER_ROLE):
    state = {"k": initial_k, "role": initial_role, "save": False}
    info = backend_info()

    print("=" * 60)
    print("RAG-система. Интерактивный режим.")
    print(f"Backend: {info['backend']} ({info['model']})")
    print(f"k={state['k']}, role={state['role']}")
    print("Введите :help для справки, :q для выхода.")
    print("=" * 60)

    while True:
        try:
            user_input = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nВыход.")
            break

        if not user_input:
            continue

        # --- Команды ---
        if user_input == ":q":
            print("Выход.")
            break

        if user_input == ":help":
            print(HELP_TEXT)
            continue

        if user_input == ":show":
            print(f"  k={state['k']}, role={state['role']}, "
                  f"save={'on' if state['save'] else 'off'}")
            continue

        if user_input.startswith(":k "):
            try:
                new_k = int(user_input[3:].strip())
                if new_k < 1:
                    raise ValueError
                state["k"] = new_k
                print(f"  k = {new_k}")
            except ValueError:
                print("  Ожидается целое число >= 1, например :k 6")
            continue

        if user_input.startswith(":role "):
            new_role = user_input[6:].strip().lower()
            if new_role not in ("all", "security"):
                print("  Допустимые роли: all, security")
            else:
                state["role"] = new_role
                print(f"  role = {new_role}")
            continue

        if user_input.startswith(":save "):
            flag = user_input[6:].strip().lower()
            if flag in ("on", "off"):
                state["save"] = (flag == "on")
                print(f"  save = {flag}")
            else:
                print("  Использование: :save on | :save off")
            continue

        # --- Обычный вопрос ---
        try:
            result = rag_answer(user_input, k=state["k"], role=state["role"])
        except Exception as e:
            print(f"\n[ОШИБКА] {type(e).__name__}: {e}")
            continue

        print_result(result)
        if state["save"]:
            append_run(result)
            print(f"Сохранено в {RUNS_PATH}")


# ---------------------------------------------------------------
# Точка входа
# ---------------------------------------------------------------

def main():
    interactive_mode()


if __name__ == "__main__":
    main()