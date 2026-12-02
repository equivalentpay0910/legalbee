"""
LegalBee - the full pipeline: rules -> retrieval -> LLM -> answer

From the terminal (top of the repo):
    python pipeline.py "Can my landlord keep my whole deposit?" deposit

From the Streamlit app (Shruthi):
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
    from pipeline import answer
    result = answer(question, topic)

answer() returns a dict:
    answer       plain-language text from the LLM (with [chunk-id] citations)
    sources      laws used: citation, url, last_verified, subsections cited
    referrals    next-step contacts for the domain
    disclaimer   always present
    domain, topic, law_ids, mode, checks (guardrail results)
"""

from pathlib import Path

import yaml

from llm.explain import DISCLAIMER, NOT_COVERED, explain
from retrieval.search import load_chunks, search
from rules.match import load_topic_map, match

ROOT = Path(__file__).resolve().parent
REFERRALS_FILE = ROOT / "rules" / "referrals.yaml"
KEY_SECTIONS_FILE = ROOT / "rules" / "key_sections.yaml"
IMMIGRATION_NOTE = ("Immigration rules are high-stakes and change often. "
                    "Check with SJSU ISSS or an accredited representative before acting.")


def domain_of(topic):
    key = topic.strip().lower().replace(" ", "_").replace("-", "_")
    for domain, topics in load_topic_map().items():
        if key in (topics or {}):
            return domain
    return "out_of_scope"


def referrals_for(domain):
    if not REFERRALS_FILE.exists():
        return []
    data = yaml.safe_load(REFERRALS_FILE.read_text(encoding="utf-8")) or {}
    return data.get(domain) or data.get("out_of_scope") or []


def key_sections(topic):
    """Chunk IDs that are always included for this topic (rules/key_sections.yaml)."""
    if not KEY_SECTIONS_FILE.exists():
        return []
    data = yaml.safe_load(KEY_SECTIONS_FILE.read_text(encoding="utf-8")) or {}
    return list(data.get(topic.strip().lower().replace(" ", "_").replace("-", "_")) or [])


def retrieve(question, topic, top_k=4):
    """Rules pick the laws, then search ranks chunks inside them; key sections always go first."""
    domain = domain_of(topic)
    law_ids = match(topic) if domain != "out_of_scope" else []
    if not law_ids:
        return domain, law_ids, []
    found = search(question, law_ids, top_k=top_k)
    by_id = {c["chunk_id"]: c for c in load_chunks()}
    pinned = [by_id[cid] for cid in key_sections(topic) if cid in by_id and by_id[cid]["law_id"] in law_ids]
    pinned_ids = {c["chunk_id"] for c in pinned}
    return domain, law_ids, pinned + [c for c in found if c["chunk_id"] not in pinned_ids]


def _sources(chunks, cited):
    by_law = {}
    for c in chunks:
        entry = by_law.setdefault(c["law_id"], {
            "law_id": c["law_id"], "law_name": c["law_name"], "citation": c["citation"],
            "url": c["source_url"], "last_verified": c["last_verified"], "subsections": [],
        })
        if c["chunk_id"] in cited:
            entry["subsections"].append(c["subsection"])
    # only laws the answer actually cited; fall back to all retrieved laws
    used = [s for s in by_law.values() if s["subsections"]]
    return used or list(by_law.values())


def answer(question, topic, top_k=4):
    domain, law_ids, chunks = retrieve(question, topic, top_k=top_k)
    result = explain(question, chunks)

    text = result["answer"]
    if domain == "immigration" and result["mode"] != "no_sources":
        text = f"{text}\n\n{IMMIGRATION_NOTE}"

    return {
        "answer": text,
        "sources": _sources(chunks, set(result["checks"]["cited"])) if chunks else [],
        "referrals": referrals_for(domain),
        "disclaimer": DISCLAIMER,
        "domain": domain,
        "topic": topic,
        "law_ids": law_ids,
        "retrieved": [c["chunk_id"] for c in chunks],
        "mode": result["mode"],
        "checks": result["checks"],
    }


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3:
        print('usage: python pipeline.py "your question" <topic>   e.g. deposit, repairs, eviction')
        sys.exit(1)
    r = answer(sys.argv[1], sys.argv[2])
    print(f"\nTopic: {r['topic']}  ->  laws {r['law_ids'] or 'none (out of scope)'}  [{r['mode']}]\n")
    print(r["answer"], "\n")
    for s in r["sources"]:
        subs = ", ".join(f"({x})" for x in s["subsections"])
        print(f"Source: {s['citation']} {subs}  last checked {s['last_verified']}\n        {s['url']}")
    for ref in r["referrals"]:
        print(f"Next step: {ref['name']}: {ref['url']}")
    print(f"\n{r['disclaimer']}")
    if r["checks"]["ungrounded"] or r["checks"]["advice_language"]:
        print(f"\n[guardrail] ungrounded={r['checks']['ungrounded']} advice={r['checks']['advice_language']}")
