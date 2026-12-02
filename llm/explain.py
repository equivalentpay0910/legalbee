"""
LegalBee - LLM step (explain retrieved law in plain English)

    from llm.explain import explain
    result = explain("Can my landlord keep my deposit?", chunks)
    print(result["answer"])

Uses Groq (free tier) with the Llama 3.3 70B model. Put your key in a .env
file at the top of the repo (never commit it):

    GROQ_API_KEY=gsk_...

No key, or no internet? It runs in DRY RUN mode: it returns the top source's
text instead of an AI answer, so the rest of the pipeline can still be tested.

Guardrails built in:
  - the model only sees the retrieved chunks
  - citations that point to chunks it wasn't given are flagged ("ungrounded")
  - no chunks -> "not covered" without calling the model
  - advice language ("you should", "I recommend") is flagged
  - the disclaimer is always added by the app, not trusted to the model
"""

import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPT_FILE = Path(__file__).resolve().parent / "prompts" / "system.md"
MODEL = os.getenv("LEGALBEE_MODEL", "openai/gpt-oss-120b")
NOT_COVERED = "This isn't covered in our sources."
DISCLAIMER = "LegalBee gives legal information, not legal advice."

BRACKETS = re.compile(r"\[([^\]]+)\]")
CHUNK_ID = re.compile(r"[0-9]*[A-Z]{2,}[A-Z0-9]*-[0-9][A-Za-z0-9.\-]*")
# Odd characters some models put in citations, e.g. 【CIV-1950.5-h】 or a zero-width space
_ODD_CHARS = {"\u3010": "[", "\u3011": "]", "\u200b": "", "\u200c": "", "\u200d": "", "\ufeff": "",
              "\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-"}
ADVICE_PHRASES = ["you should", "i recommend", "i advise", "i suggest"]


def _load_env():
    """Read GROQ_API_KEY from .env if python-dotenv is installed."""
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
    except ImportError:
        pass


def format_sources(chunks):
    lines = []
    for c in chunks:
        lines.append(f"[{c['chunk_id']}] ({c['citation']}, subsection {c['subsection']})\n{c['text']}")
    return "\n\n".join(lines)


def build_messages(question, chunks):
    system = PROMPT_FILE.read_text(encoding="utf-8")
    user = f"QUESTION:\n{question}\n\nSOURCES:\n{format_sources(chunks)}"
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def normalize(text):
    """Turn look-alike brackets/hyphens into plain ones so citations display and check correctly."""
    for odd, plain in _ODD_CHARS.items():
        text = text.replace(odd, plain)
    return text


def find_citations(answer):
    """Chunk IDs cited in [brackets], including [CIV-1950.5-h (2)] and [A; B]."""
    ids = []
    for inside in BRACKETS.findall(normalize(answer)):
        ids += [m.rstrip(".-") for m in CHUNK_ID.findall(inside)]
    return list(dict.fromkeys(ids))


def check_answer(answer, chunks):
    """Guardrail checks on the model's answer."""
    allowed = {c["chunk_id"] for c in chunks}
    cited = find_citations(answer)
    ungrounded = [cid for cid in cited if cid not in allowed]
    lowered = answer.lower()
    advice = [p for p in ADVICE_PHRASES if p in lowered]
    not_covered = NOT_COVERED.lower().rstrip(".") in lowered
    return {
        "cited": cited,
        "ungrounded": ungrounded,
        "has_citation": bool(cited),
        "advice_language": advice,
        "not_covered": not_covered,
    }


def _call_groq(messages):
    from groq import Groq
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    resp = client.chat.completions.create(
        model=MODEL, messages=messages, temperature=0.1, max_tokens=1500
    )
    return normalize(resp.choices[0].message.content.strip())


def _dry_run_answer(chunks):
    top = chunks[0]
    return f"(dry run, no AI) Most relevant law: {top['text'][:300]}... [{top['chunk_id']}]"


def explain(question, chunks):
    """
    Returns {"answer", "mode", "checks"}.
    mode = "llm", "dry_run" or "no_sources".
    """
    if not chunks:
        return {"answer": NOT_COVERED, "mode": "no_sources",
                "checks": check_answer(NOT_COVERED, [])}

    _load_env()
    if os.getenv("GROQ_API_KEY"):
        try:
            answer, mode = _call_groq(build_messages(question, chunks)), "llm"
        except Exception as err:
            print(f"[explain] Groq call failed ({err.__class__.__name__}: {err}); using dry run")
            answer, mode = _dry_run_answer(chunks), "dry_run"
    else:
        answer, mode = _dry_run_answer(chunks), "dry_run"

    return {"answer": answer, "mode": mode, "checks": check_answer(answer, chunks)}
