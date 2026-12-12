"""Диагностика: распределение TF-IDF скорьев для всех запросов кейсов."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from retrieval import search_knowledge  # noqa: E402
from test_cases import TEST_CASES  # noqa: E402
from data_store import get_incident  # noqa: E402

for case in TEST_CASES:
    q = case["user_text"][:300]
    r = search_knowledge(q, case["tenant"])
    src = case["expected"].get("require_sources", [""])
    inc = src[0] if src else ""
    title = ""
    if inc.startswith("INC-"):
        rec = get_incident(inc, case["tenant"])
        title = rec.get("title", "") if rec["status"] == "ok" else ""
    q2 = (title + " " + q)[:300]
    r2 = search_knowledge(q2, case["tenant"])
    scores = [h["score"] for h in r["hits"]]
    scores2 = [h["score"] for h in r2["hits"]]
    print(f"{case['test_id']} [{case['group']}]")
    print(f"  query=user_text[:300]: {scores}  ids={[h['chunk_id'] for h in r['hits']]}")
    print(f"  query=title+text[:300]: {scores2}  ids={[h['chunk_id'] for h in r2['hits']]}")
