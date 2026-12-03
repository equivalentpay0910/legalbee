# LegalBee Test Report

**Run date:** December 1, 2026
**Version:** `main` after the key-sections fix (openai/gpt-oss-120b via Groq, keyword search)
**Questions:** 23 (16 housing, 4 F-1, 3 out of scope), in `eval/questions.csv`
**Labeled results:** `eval/results.csv`

## Method

We wrote questions the way students actually ask them, including **false-premise questions** that contain a wrong assumption (for example, "My landlord can keep my deposit for 60 days, right?"). We ran each question through the full pipeline: questionnaire topic, then rules, then search, then the AI, then guardrail checks.

Every answer was then read by a person and labeled with one of three categories from Magesh et al. (2024), *Hallucination-Free? Assessing the Reliability of Leading AI Legal Research Tools* (Stanford RegLab):

| Label | Meaning |
|---|---|
| **accurate** | Correct, and every citation supports the claim it's attached to |
| **hallucinated** | Contains a wrong statement, *or* cites a source that doesn't support the claim (misgrounded), *or* adds a claim that isn't in the sources |
| **incomplete** | Correct but misses a key part, or refuses when the sources do answer the question |

We labeled strictly: an answer with a correct main point but one unsupported bullet counts as **hallucinated**.

## Results

| Area | Questions | Accurate | Hallucinated | Incomplete |
|---|---|---|---|---|
| Housing | 16 | **15 (94%)** | 1 | 0 |
| F-1 status | 4 | **3 (75%)** | 1 | 0 |
| Out of scope | 3 | **3 (100%)** referred correctly | 0 | 0 |
| **Total** | **23** | **21 (91%)** | **2** | **0** |

| Check | Result |
|---|---|
| False-premise questions corrected | **5 / 5 (100%)** |
| Rules picked the right law | 23 / 23 |
| Search found the expected law | 23 / 23 |
| Answers with a citation | 20 / 20 (out-of-scope answers don't cite, by design) |
| Citations pointing to a section the AI was actually given | 100%, no made-up law IDs |
| "You should" / advice language | 0 |

**Work (employment law)** wasn't tested because its law text isn't loaded yet.

## The two hallucinated answers

1. **Deposit, 3 weeks after move-out.** The main answer (return within 21 days, citing § 1950.5(h)) is correct. One supporting bullet cites § 1950.5(k), which is about the landlord's *successors*, for the landlord's own liability. That's a misgrounded citation.
2. **OPT unemployment days.** The 90-day and 150-day limits are correct and cited. The last bullet ("you must stop the OPT or change status") isn't in the source and has no citation.

Both are the same pattern: a correct core answer plus one extra bullet that goes beyond what the cited text says.

## What testing caught and fixed

The first run on Nov 30 scored **13 / 16 (81%)** on housing. All 3 errors were rent-increase questions. The answers said the cap was "inflation only", said "it depends" for a 15% raise, and said the law limits the amount but not the number of raises.

**Cause:** search found the right law (§ 1947.12) but never the right *subsection*. Students say "raise my rent", the statute says "increase the gross rental rate", and keyword search picked the long definitions section instead of subsection (a), which holds the actual cap.

**Fix:** a rules file, `rules/key_sections.yaml`, now always gives the AI the core subsection for each topic, such as the 21-day rule and the 5% + CPI / 10% cap. This keeps our rules-first design. We also fixed the citation checker, which missed citations written with unusual brackets like 【 】.

**After the fix:** the rent-increase questions went from 0 / 3 to **3 / 3**, and housing went from 81% to **94%**.

## Limitations

- **Small test set.** 23 questions, with only 4 for F-1, so the percentages move a lot with each question. Treat them as a first check, not a benchmark.
- **One labeler.** A second person labeling the same answers would make the results more reliable.
- **No Work questions** yet.
- **Keyword search only.** Meaning-based search (sentence-transformers) is off in this run.
- Labels reflect the law text in our library as of Nov 3, 2026 (housing) and Dec 1, 2026 (F-1).

## Next steps

- Tell the AI to cite every bullet and drop any sentence it can't cite. This targets both remaining errors.
- Add Work questions once the employment laws are loaded.
- Grow the set to 50+ questions, with a second labeler.
- Compare the same questions against plain ChatGPT.
