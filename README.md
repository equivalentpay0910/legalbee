# LegalBee 🐝

**Legal information you can check.** LegalBee helps young Californians (college students, young renters and F-1 students) understand the laws that affect them, in plain English, with a link to the official law behind every answer.

Built by the SJSU Responsible Computing Club, Fall 2026.

**Try it:** [[live app link](LIVE_LINK_HERE](https://legalbee.streamlit.app/))

> LegalBee gives legal information, not legal advice. Every answer links to the official law so you can check it yourself.

## What it covers

| Area | Topics | Laws |
| --- | --- | --- |
| Housing | Security deposits, repairs, eviction, rent increases | CA Civil Code §§ 1941.1, 1942, 1946.2, 1947.12, 1950.5; Code of Civil Procedure § 1161 |
| Work | Minimum wage, overtime, meal breaks, pay stubs, sick leave, final paycheck, unpaid wages, retaliation | CA Labor Code §§ 98.6, 201, 202, 203, 226, 246, 510, 512, 1182.12, 1194 |
| F-1 status | On- and off-campus work, CPT, OPT, STEM OPT, unemployment on OPT, travel | 8 CFR 214.2(f) |

**Not covered:** criminal law, business law, other states, and personal legal advice. Those questions get a short "LegalBee doesn't cover this" message and a place to get free help.

## How it works

```
 Questionnaire ──▶ Rules ──▶ Search ──▶ AI explanation ──▶ Answer
 (area + issue)   (no AI)   (official    (only uses the     (plain English,
                             law text)    text it's given)   sources, next steps)
```

1. **Questionnaire** (`rules/questionnaire.yaml`): the user picks an area (Housing, Work, F-1) and answers a few multiple-choice questions.
2. **Rules** (`rules/match.py`): fixed logic, no AI. The answers pick a topic, and `rules/topic_map.yaml` turns the topic into a list of law IDs. Out-of-scope answers stop here with a referral.
3. **Search** (`retrieval/search.py`): looks only inside those laws and finds the subsections that best match the user's question.
4. **AI explanation** (`llm/`): the AI explains only the subsections it was given, cites each one (for example `[CIV-1950.5-g]`), and says when it doesn't know.
5. **Answer** (`app/main.py`): the website shows the explanation, each source linked to its official page with a "last checked" date, next steps, and the disclaimer.

Because the rules pick the laws before the AI sees anything, the AI can't wander into laws we haven't checked.

## Run it on your laptop

You need Python 3.9 or newer and Git.

```bash
git clone https://github.com/equivalentpay0910/legalbee.git
cd legalbee
pip3 install -r requirements.txt
```

Get a free API key from [console.groq.com](https://console.groq.com) and save it in a file called `.env` in the `legalbee` folder:

```
GROQ_API_KEY=your-key-here
```

`.env` is in `.gitignore`, so it is never uploaded. **Never put an API key in the code.** The repo is public.

Then:

```bash
python3 ingestion/chunk_laws.py        # build data/chunks.json from data/raw/
python3 rules/check_chunks.py          # check every chunk against docs/schema.md
streamlit run app/main.py              # open the website
```

Try the pieces on their own:

```bash
python3 rules/match.py                 # answer the questionnaire in the terminal
python3 pipeline.py "My landlord kept my whole deposit" deposit
```

## Project structure

```
legalbee/
├── data/
│   ├── sources.csv        # one row per law: ID, citation, official URL, dates
│   ├── raw/               # official law text, one file per law ID
│   └── chunks.json        # laws split into subsections (built by the chunker)
├── ingestion/             # chunk_laws.py: raw text → chunks
├── rules/                 # questionnaire, topic map, matching, chunk checker
├── retrieval/             # search over the chunks
├── llm/                   # prompts and the explanation step
├── app/                   # Streamlit website
├── eval/                  # test questions and accuracy results
└── docs/                  # schema, decisions, maintenance notes
```

## How to add a new law

The full step-by-step guide is **"How to load a law"** in the team's build plan doc. The short version:

1. Add a row to the Sources tab and to `data/sources.csv`. Use the Law ID format from [`docs/schema.md`](docs/schema.md) (for example `LAB-510`), the official URL, and dates as `YYYY-MM-DD`.
2. Copy the law text from the official page (leginfo or eCFR) into `data/raw/<Law ID>.txt`, with each (a), (b), (c) on its own line.
3. Run `git pull`, then `python3 ingestion/chunk_laws.py`.
4. Run `python3 rules/check_chunks.py`. It must say **All good**.
5. Spot-check 5 chunks against the official page.
6. To make the law reachable, add it to a topic in `rules/topic_map.yaml`.
7. Upload the `.txt` file and `chunks.json` in a pull request.

When a law changes, update its text in `data/raw/`, set **Last verified** to today, and rerun steps 3 to 5. See [`docs/maintenance.md`](docs/maintenance.md) for what changes and when.

## Responsible design

- **Official sources only:** leginfo.legislature.ca.gov, eCFR, and government agency pages. No blogs or law-firm sites.
- **Every claim is cited** and linked to the official text, with the date someone last checked it.
- **The AI only explains** text it's given. If the answer isn't there, it says so.
- **Sensitive questions are optional,** and user answers are not stored.
- **F-1 answers always point to SJSU ISSS** and your DSO before acting.
- **Tested** with real student questions, including trick questions and out-of-scope ones (`eval/`).

## Team

Esha Hooda (project co-lead) · Khushi Chetty (project co-lead) · Asthra Meadipudi (rules and schema) · Shruthi Raghavan (frontend and housing) · Pavithra Dasu Muralidharan (work)


## Contributing

1. Make a new branch. Don't work on `main`.
2. Commit with a clear message.
3. Open a pull request and get one teammate to review it before merging.
