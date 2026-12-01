"""
LegalBee - retrieval step (Esha)

Given a question and the law IDs the rules step picked, return the most
relevant chunks. Never searches outside the matched laws.

    from retrieval.search import search
    results = search("Can my landlord keep my deposit?", ["CIV-1950.5"])

Ranking is HYBRID:
  - keywords (BM25): catches exact words like "1950.5" or "deposit"
  - meaning (sentence-transformers embeddings): catches the same idea in different words
Both scores are scaled to 0-1 and averaged. If the embedding model isn't
installed (pip install sentence-transformers), it falls back to keywords only.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHUNKS_FILE = ROOT / "data" / "chunks.json"
MODEL_NAME = "all-MiniLM-L6-v2"
KEYWORD_WEIGHT = 0.5  # 0.5 = equal mix of keywords and meaning

_model = None


def load_chunks():
    return json.loads(CHUNKS_FILE.read_text(encoding="utf-8"))


def _tokens(text):
    return re.findall(r"[a-z0-9.]+", text.lower())


def _scale(scores):
    """Scale a list of scores to 0-1 so two kinds of score can be averaged."""
    lo, hi = min(scores), max(scores)
    if hi == lo:
        return [1.0 if hi > 0 else 0.0 for _ in scores]
    return [(s - lo) / (hi - lo) for s in scores]


def _get_model():
    """Load the embedding model once; return None if it isn't available."""
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            _model = SentenceTransformer(MODEL_NAME)
        except Exception as err:  # not installed, or no internet for first download
            print(f"[search] embeddings unavailable ({err.__class__.__name__}); using keyword ranking")
            _model = False
    return _model or None


def _meaning_scores(question, candidates, model):
    from sentence_transformers import util
    q_vec = model.encode(question, convert_to_tensor=True)
    c_vecs = model.encode([c["text"] for c in candidates], convert_to_tensor=True)
    row = util.cos_sim(q_vec, c_vecs)[0]
    return [float(x) for x in (row.tolist() if hasattr(row, "tolist") else row)]


def _keyword_scores(question, candidates):
    from rank_bm25 import BM25Okapi
    bm25 = BM25Okapi([_tokens(c["text"]) for c in candidates])
    return list(bm25.get_scores(_tokens(question)))


def search(question, law_ids, top_k=4):
    """Return up to top_k chunks from the given laws, best match first."""
    wanted = set(law_ids)
    candidates = [c for c in load_chunks() if c["law_id"] in wanted]
    if not candidates:
        return []

    keyword = _scale(_keyword_scores(question, candidates))
    model = _get_model()
    if model:
        meaning = _scale(_meaning_scores(question, candidates, model))
        scores = [KEYWORD_WEIGHT * k + (1 - KEYWORD_WEIGHT) * m for k, m in zip(keyword, meaning)]
    else:
        scores = keyword

    ranked = sorted(zip(scores, candidates), key=lambda pair: pair[0], reverse=True)
    return [dict(chunk, score=round(float(score), 3)) for score, chunk in ranked[:top_k]]


if __name__ == "__main__":
    import sys
    q = sys.argv[1] if len(sys.argv) > 1 else "How long does my landlord have to return my deposit?"
    laws = sys.argv[2].split(",") if len(sys.argv) > 2 else ["CIV-1950.5"]
    for hit in search(q, laws):
        print(f"{hit['score']:>6}  {hit['chunk_id']:<16} {hit['text'][:90]}...")
