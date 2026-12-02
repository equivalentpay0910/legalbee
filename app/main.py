"""
LegalBee website (Shruthi)

Run from the top of the repo:
    streamlit run app/main.py

Screen 1: the questionnaire (from rules/questionnaire.yaml) + "describe your situation".
Screen 2: the answer, the sources (law name linked to the official URL, last checked),
          next steps, and the disclaimer.
"""

import base64
import html
import sys
from datetime import datetime
from pathlib import Path

import streamlit as st

# `streamlit run app/main.py` only puts the app/ folder on Python's path, so add the
# top of the repo too. Without this, `from pipeline import answer` fails.
APP_DIR = Path(__file__).resolve().parent
ROOT = APP_DIR.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline import answer, referrals_for  # noqa: E402
from rules.match import load_area_question, load_questionnaire, run_questionnaire  # noqa: E402

ASSETS = APP_DIR / "assets"
FOOTER = ("LegalBee gives legal information, not legal advice. "
          "Built by the SJSU Responsible Computing Club.")


def _asset(name):
    path = ASSETS / name
    return path if path.exists() else None


st.set_page_config(
    page_title="LegalBee | Legal information you can check",
    page_icon=str(_asset("favicon.png") or "🐝"),
    layout="centered",
    initial_sidebar_state="collapsed",
)


st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600&family=Inter:wght@400;500;600;700&display=swap');

    :root {
        --white: #FFFFFF;
        --butter-tint: #FFF9E3;
        --butter: #FBE38E;
        --blue: #E6EFFC;
        --blue-border: #CFE0F7;
        --charcoal: #2E2A24;
        --muted: #6B6458;
    }

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        color: var(--charcoal);
    }

    .stApp { background: var(--white); }

    .block-container {
        max-width: 900px;
        padding: 2.25rem 1.25rem 4rem;
    }

    [data-testid="stHeader"] { background: var(--white); }
    [data-testid="stToolbar"] { right: 1rem; }

    .bee-header {
        position: relative;
        overflow: hidden;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1.5rem;
        padding: 1.1rem 1.25rem;
        margin-bottom: 1.2rem;
        border: 1px solid var(--blue-border);
        border-radius: 16px;
        background-color: var(--butter-tint);
    }

    .brand { display: flex; align-items: center; }
    .brand img { display: block; height: 2.75rem; width: auto; }
    .brand-name {
        margin: 0;
        font-family: 'Cormorant Garamond', Georgia, serif;
        font-size: 2rem;
        font-weight: 600;
    }

    .tagline {
        position: relative;
        z-index: 1;
        margin: 0;
        color: var(--muted);
        font-size: 0.82rem;
        text-align: right;
    }

    .notice {
        margin: 0 0 2rem;
        padding: 0.65rem 0.9rem;
        border-left: 3px solid var(--butter);
        background: var(--white);
        color: var(--muted);
        font-size: 0.82rem;
    }

    .eyebrow {
        margin: 0 0 0.45rem;
        color: var(--muted);
        font-size: 0.76rem;
        font-weight: 700;
        letter-spacing: 0.1em;
        text-transform: uppercase;
    }

    h1, h2, h3 {
        color: var(--charcoal) !important;
        font-family: 'Cormorant Garamond', Georgia, serif !important;
        font-weight: 600 !important;
        letter-spacing: -0.02em;
    }

    h1 { font-size: clamp(2.3rem, 7vw, 4rem) !important; line-height: 0.98 !important; }
    h2 { font-size: 2rem !important; }
    h3 { font-size: 1.45rem !important; }

    .intro { max-width: 640px; margin-bottom: 2rem; }
    .intro p { color: var(--muted); font-size: 1.05rem; line-height: 1.7; }

    .step-row {
        display: flex;
        align-items: center;
        gap: 0.65rem;
        margin: 0 0 1.15rem;
        color: var(--muted);
        font-size: 0.8rem;
        font-weight: 600;
    }

    .step {
        display: grid;
        width: 1.8rem;
        height: 1.8rem;
        place-items: center;
        clip-path: polygon(25% 6%, 75% 6%, 100% 50%, 75% 94%, 25% 94%, 0 50%);
        background: var(--blue);
        color: var(--charcoal);
    }

    .step.active { background: var(--butter); }
    .step-line { width: 2.2rem; height: 1px; background: var(--blue-border); }

    [data-testid="stVerticalBlockBorderWrapper"] {
        border-color: var(--blue-border) !important;
        border-radius: 16px !important;
    }

    label, [data-testid="stWidgetLabel"] p {
        color: var(--charcoal) !important;
        font-size: 0.9rem !important;
        font-weight: 600 !important;
    }

    [data-baseweb="select"] > div, textarea {
        border-color: var(--blue-border) !important;
        border-radius: 10px !important;
        background: var(--white) !important;
        color: var(--charcoal) !important;
    }

    textarea { min-height: 150px !important; font-size: 1rem !important; line-height: 1.6 !important; }
    [data-baseweb="select"] > div:focus-within, textarea:focus {
        border-color: var(--charcoal) !important;
        box-shadow: 0 0 0 2px var(--butter) !important;
    }

    .stButton > button {
        width: 100%;
        min-height: 3rem;
        border: 1px solid var(--charcoal);
        border-radius: 10px;
        background: var(--charcoal);
        color: var(--white);
        font-size: 1rem;
        font-weight: 600;
    }

    .stButton > button:hover, .stButton > button:focus { background: var(--charcoal); color: var(--butter); border-color: var(--charcoal); }

    [role="radiogroup"] button[aria-checked="true"] {
        border-color: var(--charcoal) !important;
        background: var(--butter) !important;
        color: var(--charcoal) !important;
        font-weight: 600;
    }

    .your-question {
        margin: 0 0 1.25rem;
        padding: 0.8rem 1rem;
        border-left: 3px solid var(--blue-border);
        color: var(--muted);
        font-size: 0.95rem;
        font-style: italic;
    }

    .source-card, .referral-card {
        margin: 0.75rem 0;
        padding: 1rem 1.1rem;
        border: 1px solid var(--blue-border);
        border-radius: 12px;
        background: var(--blue);
    }

    .source-name, .referral-name { font-weight: 700; }
    .source-meta, .referral-when { margin-top: 0.3rem; color: var(--muted); font-size: 0.82rem; }
    .referral-card a { color: var(--charcoal); font-weight: 700; text-decoration-thickness: 1px; }

    .source-links { display: flex; flex-wrap: wrap; align-items: center; gap: 0.75rem; margin-top: 0.7rem; }
    .source-card a.official-pill {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border: 1px solid var(--charcoal);
        border-radius: 999px;
        background: var(--white);
        color: var(--charcoal);
        font-size: 0.8rem;
        font-weight: 600;
        text-decoration: none;
    }
    .source-card a.official-pill:hover { background: var(--butter); }
    .source-date { color: var(--muted); font-size: 0.82rem; }

    .st-key-answer_card {
        padding: 1.25rem 1.35rem;
        border: 1px solid var(--butter);
        border-radius: 16px;
        background: var(--butter-tint);
    }
    .answer-label {
        display: inline-block;
        margin: 0 0 0.25rem;
        padding: 0.2rem 0.7rem;
        border-radius: 999px;
        background: var(--butter);
        color: var(--charcoal);
        font-size: 0.76rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
    }

    .referral-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; margin: 0.75rem 0; }
    .referral-grid .referral-card { margin: 0; }

    .site-footer {
        margin-top: 3rem;
        padding-top: 1rem;
        border-top: 1px solid var(--blue-border);
        color: var(--muted);
        font-size: 0.8rem;
        line-height: 1.5;
        text-align: center;
    }

    @media (max-width: 600px) {
        .block-container { padding: 1rem 0.85rem 3rem; }
        .bee-header { align-items: flex-start; flex-direction: column; gap: 0.7rem; }
        .tagline { text-align: left; }
        .step-line { width: 1.1rem; }
        .referral-grid { grid-template-columns: 1fr; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------- shared pieces ----------

def header():
    logo = _asset("logo-horizontal.png")
    if logo:
        data = base64.b64encode(logo.read_bytes()).decode()
        brand = f'<img src="data:image/png;base64,{data}" alt="LegalBee">'
    else:
        brand = '<p class="brand-name">LegalBee</p>'
    st.markdown(
        f"""
        <header class="bee-header">
            <div class="brand">{brand}</div>
            <p class="tagline">Legal information you can check</p>
        </header>
        <p class="notice">Legal information, not legal advice.</p>
        """,
        unsafe_allow_html=True,
    )


def footer():
    st.markdown(f'<footer class="site-footer">{html.escape(FOOTER)}</footer>', unsafe_allow_html=True)


def nice_date(value):
    """'2026-11-03' -> 'Nov 3, 2026'. Anything we can't read is shown as it is."""
    if not value:
        return "date not available"
    try:
        d = datetime.strptime(str(value)[:10], "%Y-%m-%d")
    except ValueError:
        return str(value)
    return f"{d:%b} {d.day}, {d.year}"


def steps(active):
    def s(n, label):
        cls = "step active" if n == active else "step"
        return f'<span class="{cls}">{n}</span><span>{label}</span>'
    st.markdown(
        f'<div class="step-row">{s(1, "Your situation")}<span class="step-line"></span>{s(2, "Your answer")}</div>',
        unsafe_allow_html=True,
    )


def referral_cards(referrals):
    cards = []
    for ref in referrals:
        name = html.escape(ref.get("name", "Helpful resource"))
        url = html.escape(ref.get("url", "#"), quote=True)
        when = ref.get("when", "")
        when_html = f"<div class='referral-when'>{html.escape(when)}</div>" if when else ""
        cards.append(
            f'<div class="referral-card"><div class="referral-name">'
            f'<a href="{url}" target="_blank">{name} ↗</a></div>{when_html}</div>'
        )
    st.markdown(f'<div class="referral-grid">{"".join(cards)}</div>', unsafe_allow_html=True)


def start_over():
    for key in list(st.session_state.keys()):
        del st.session_state[key]


# ---------- screen 1: questionnaire ----------

def questionnaire_screen():
    st.markdown(
        '<div class="intro"><p class="eyebrow">A clearer starting point</p>'
        "<h1>What's going on?</h1>"
        "<p>Answer a few quick questions and tell us what is happening. LegalBee finds "
        "plain-English information and the official California sources to check next.</p></div>",
        unsafe_allow_html=True,
    )
    steps(1)

    area_q = load_area_question()
    area_choices = area_q["choices"]

    with st.container(border=True):
        area_index = st.pills(
            area_q["question"], range(len(area_choices)),
            format_func=lambda i: area_choices[i]["label"], key="q_area",
        )
        if area_index is None:
            return
        area_choice = area_choices[area_index]

        answers = {"area": area_choice["value"]}

        # "Something else" for the area: nothing more to ask
        if "out_of_scope" not in area_choice:
            for q in load_questionnaire(area_choice["area"]):
                choice = st.selectbox(
                    q["question"], q["choices"], index=None,
                    format_func=lambda c: c["label"], placeholder="Choose one",
                    key=f"q_{area_choice['area']}_{q['id']}",
                )
                if choice is not None:
                    answers[q["id"]] = choice["value"]
                    if "out_of_scope" in choice:
                        break  # no point asking the rest

        checked = run_questionnaire(answers)

        # Out of scope: say so straight away, no question box
        if checked["out_of_scope"]:
            st.info(checked["out_of_scope"])
            referral_cards(referrals_for("out_of_scope"))
            return

        unanswered = [q for q in load_questionnaire(checked["area"]) if q["id"] not in answers]
        question = st.text_area(
            "Describe your situation",
            placeholder="Share the key facts and dates, and what you are trying to understand.",
            key="q_text",
        )
        submitted = st.button("Get answer", type="primary")

    if not submitted:
        return
    if unanswered:
        st.warning("Please answer every question above first.")
        return
    if not question.strip():
        st.warning("Please describe your situation so LegalBee can look for relevant information.")
        return

    with st.spinner("Checking the law..."):
        result = answer(question.strip(), checked["topic"])

    st.session_state["result"] = result
    st.session_state["notes"] = checked["notes"]
    st.session_state["question"] = question.strip()
    st.rerun()


# ---------- screen 2: answer ----------

def answer_screen():
    result = st.session_state["result"]
    steps(2)

    st.markdown(
        f'<p class="your-question">“{html.escape(st.session_state["question"])}”</p>',
        unsafe_allow_html=True,
    )

    with st.container(key="answer_card"):
        st.markdown('<span class="answer-label">Answer</span>', unsafe_allow_html=True)
        # The AI's answer is Markdown, so render it as Markdown (not inside raw HTML)
        st.markdown(result.get("answer") or "No answer was returned.")
        if result.get("mode") == "dry_run":
            st.caption("Test mode: no AI key found, so this shows the most relevant law text instead of an AI answer.")

    for note in st.session_state.get("notes", []):
        st.info(note)

    st.markdown("## Sources to check")
    sources = result.get("sources") or []
    if sources:
        for src in sources:
            name = html.escape(src.get("law_name") or src.get("citation", "Official source"))
            citation = html.escape(src.get("citation", ""))
            url = html.escape(src.get("url", "#"), quote=True)
            subs = src.get("subsections") or []
            subs_text = f" · subsections {html.escape(', '.join(f'({s})' for s in subs))}" if subs else ""
            checked = html.escape(nice_date(src.get("last_verified")))
            st.markdown(
                f'<div class="source-card"><div class="source-name">{name}</div>'
                f'<div class="source-meta">{citation}{subs_text}</div>'
                f'<div class="source-links">'
                f'<a class="official-pill" href="{url}" target="_blank">Official text ↗</a>'
                f'<span class="source-date">Last checked {checked}</span></div></div>',
                unsafe_allow_html=True,
            )
    else:
        st.info("No official sources matched this question.")

    st.markdown("## Next steps")
    referrals = result.get("referrals") or []
    if referrals:
        referral_cards(referrals)
    else:
        st.caption("Review the sources above and consider contacting your campus or local support office.")

    st.write("")
    if st.button("Ask another question"):
        start_over()
        st.rerun()


# ---------- page ----------

header()
if "result" in st.session_state:
    answer_screen()
else:
    questionnaire_screen()
footer()
