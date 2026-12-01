"""
LegalBee - evaluation (Esha)

Runs every question in eval/questions.csv through the pipeline and scores it.
Writes eval/results.csv and prints a summary by domain.

    python eval/run_eval.py              # full pipeline (uses Groq if GROQ_API_KEY is set)
    python eval/run_eval.py --no-llm     # rules + retrieval only, no AI calls

questions.csv columns:
    question, domain, topic, expected_answer, source_law_id, question_type, written_by
    topic         = the questionnaire topic (deposit, repairs, eviction, ...)
    question_type = normal | false premise | out of scope

Automatic checks per question:
    routing    rules picked the expected law (or no law, for out-of-scope)
    retrieval  a chunk of the expected law is in the top results
    cited      the answer cites at least one source
    grounded   every citation points to a chunk the model was actually given
    no_advice  no "you should" / "I recommend" language
    refused    out-of-scope questions get "not covered" (not an invented answer)

Human labels (fill in eval/results.csv afterwards, column `label`):
    accurate | hallucinated | incomplete   (Stanford "Hallucination-Free?" categories)
"""

import csv
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from llm.explain import check_answer  # noqa: E402
from pipeline import answer, domain_of  # noqa: E402
from retrieval.search import search  # noqa: E402
from rules.match import match  # noqa: E402

QUESTIONS = ROOT / "eval" / "questions.csv"
RESULTS = ROOT / "eval" / "results.csv"


def run_one(row, use_llm):
    q, topic = row["question"], (row.get("topic") or "").strip()
    expected = (row.get("source_law_id") or "").strip()
    out_of_scope = row.get("question_type", "").strip() == "out of scope" or not expected

    if use_llm:
        r = answer(q, topic or "none")
        law_ids, retrieved, text, checks = r["law_ids"], r["retrieved"], r["answer"], r["checks"]
    else:
        law_ids = match(topic) if topic and domain_of(topic) != "out_of_scope" else []
        chunks = search(q, law_ids) if law_ids else []
        retrieved, text = [c["chunk_id"] for c in chunks], ""
        checks = check_answer("", chunks)

    if out_of_scope:
        routing = not law_ids
        retrieval_hit = not retrieved
    else:
        routing = expected in law_ids
        retrieval_hit = any(cid.startswith(expected + "-") for cid in retrieved)

    result = {
        "question": q, "domain": row.get("domain", ""), "topic": topic,
        "question_type": row.get("question_type", ""), "expected_law": expected,
        "routing": routing, "retrieval": retrieval_hit,
        "top_chunk": retrieved[0] if retrieved else "",
        "answer": text.replace("\n", " "),
        "label": "",  # fill in by hand: accurate / hallucinated / incomplete
    }
    if use_llm:
        result.update({
            "cited": checks["has_citation"] or out_of_scope,
            "grounded": not checks["ungrounded"],
            "no_advice": not checks["advice_language"],
            "refused": checks["not_covered"] if out_of_scope else "",
            "ungrounded_ids": " ".join(checks["ungrounded"]),
        })
    return result


def main():
    use_llm = "--no-llm" not in sys.argv
    with open(QUESTIONS, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r.get("question", "").strip()]

    results = [run_one(r, use_llm) for r in rows]
    with open(RESULTS, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    checks = ["routing", "retrieval"] + (["cited", "grounded", "no_advice"] if use_llm else [])
    by_domain = defaultdict(list)
    for r in results:
        by_domain[r["domain"] or "?"].append(r)

    print(f"\nLegalBee eval: {len(results)} questions  ({'full pipeline' if use_llm else 'no LLM'})\n")
    print(f"{'domain':<14}{'n':>4}" + "".join(f"{c:>11}" for c in checks))
    for domain, rs in sorted(by_domain.items()):
        cells = "".join(f"{sum(bool(r[c]) for r in rs)}/{len(rs):<6}".rjust(11) for c in checks)
        print(f"{domain:<14}{len(rs):>4}{cells}")

    misses = [r for r in results if not (r["routing"] and r["retrieval"])]
    if misses:
        print("\nMisses to look at:")
        for r in misses:
            why = "routing" if not r["routing"] else "retrieval"
            print(f"  [{why}] {r['question'][:70]}  (expected {r['expected_law'] or 'none'}, got {r['top_chunk'] or 'nothing'})")
    print(f"\nSaved {RESULTS.relative_to(ROOT)}. Next: fill in the 'label' column by hand.")


if __name__ == "__main__":
    main()
