# L09 – Translation Loop Evaluation

Evaluation of a multi-agent round-trip translation pipeline (**English → French → Hebrew → English**): how input noise affects quality, how well automatic metrics agree with human judgment, and whether a structured translator prompt (Version B) beats a minimal one (Version A).

> **At a glance:** 20 experiments attempted per version · **13/20 valid (A)** and **14/20 valid (B)** · mean judge score **3.00 vs 3.00** · A/B test on 12 matched pairs: **H0 not rejected** (p = 0.78 judge, p = 0.65 cosine) · total measured cost **$0.416**, of which **93.8 % was testing**.

---

## Contents
1. [Project Overview](#1-project-overview)
2. [Translation Loop Architecture](#2-translation-loop-architecture)
3. [Checkpoint Evidence](#3-checkpoint-evidence)
4. [Results and Key Insights](#4-results-and-key-insights)
5. [Limitations and Lessons Learned](#5-limitations-and-lessons-learned)
6. [Full Evaluation Report](#6-full-evaluation-report)

---

## 1. Project Overview

Each source text is sent through three independent translator agents and the final English is compared with the original. The goal is not to build a translator, but to **evaluate** one:

- **Robustness:** how quality degrades as character-level or word-level noise is injected into the input.
- **Metric validity:** whether Levenshtein similarity, cosine similarity and an LLM judge agree with human labels.
- **Prompt comparison:** whether a structured prompt (B) improves on a one-line prompt (A), tested statistically.

## 2. Translation Loop Architecture

```
 original (EN) ──► [noise.py] ──► translator-fr ──► translator-he ──► translator-en ──► final (EN)
                    seed 42         EN → FR           FR → HE           HE → EN            │
                                                                                           ▼
                      judge_tools.py (Levenshtein, cosine)  ──►  Judge agent (5 checks, score 0–5)
```

| Component | Role | Files |
|---|---|---|
| Translator agents | One Haiku call per step; Version A = one-line prompt, Version B = structured prompt (checklist for names, numbers, dates, negations; Hebrew script enforced) | [.claude/agents/](.claude/agents), [versions/A](versions/A), [versions/B](versions/B) |
| Noise injection | Character or word noise at 20 % / 40 %, seed 42, applied **before the French step only** | [noise.py](noise.py) |
| Metrics | Levenshtein similarity and embedding cosine similarity, computed locally | [judge_tools.py](judge_tools.py) |
| Judge agent | Sonnet; sees only the original, the final English and precomputed metrics; answers 5 yes/no checks; score = number of true checks | [versions/judge.md](versions/judge.md) |
| Output validation | Rejects wrong-script, tagged or meta/refusal output | [langcheck.py](langcheck.py) |
| Experiment runner | Runs the 4 texts × 5 noise conditions grid, logs every attempt with tokens and cost | [run_loop.py](run_loop.py), [run_remaining.py](run_remaining.py), [runs/](runs) |
| Analysis | Noise chart, confusion matrices, paired A/B test | [plot.py](plot.py), [confusion.py](confusion.py), [ab_test.py](ab_test.py) |

**Dataset:** four English source texts ([texts/t1–t4](texts)). **Noise conditions:** none, char 0.2, char 0.4, word 0.2, word 0.4.

---

## 3. Checkpoint Evidence

### Stage 4 – Translation Loop

![Stage 4: original English and French translation of t1](screenshots/stage-04-translation-loop-1.png)

*The first half of [runs/t1-loop.md](runs/t1-loop.md): the original English abstract (t1) and its French translation, shown as source and rendered preview.*

![Stage 4: Hebrew translation and two final English back-translations](screenshots/stage-04-translation-loop-2.png)

*The second half: the Hebrew translation and two final English versions, one produced blind (a fresh agent with no context) and one in the same session.*

**What this shows:** the three-step loop runs end to end, with each language stage visible. The blind back-translation keeps the original's structure and technical terms ("enterprise tools", "least privilege", "adaptive adversaries"). The same-session version drifts in wording ("organizational tools", "identifying" instead of "detecting") while keeping the meaning. Small lexical drift like this is exactly what the later metrics must handle.

### Stage 6 – Judge Tools

![Stage 6: judge_tools.py self-test output](screenshots/stage-06-judge-tools.png)

*Output of `uv run judge_tools.py --self-test`: all sanity checks pass, followed by a table of test pairs with known meaning differences.*

**What this shows:** both metrics are implemented correctly (identity = 1.0, symmetry, `kitten`/`sitting` = 1 − 3/7). The test-pair table also shows why the two metrics cannot be trusted alone:

| Pair | Meaning | Levenshtein | Cosine |
|---|---|---:|---:|
| ORIG vs R1 | Paraphrase, same meaning | 0.7342 | **0.9838** |
| ORIG vs R3 | Name changed, negation flipped ("did not approve" → "approved") | **0.7595** | 0.6845 |

Levenshtein rates the *wrong* sentence (R3) higher than the faithful paraphrase (R1), because R3 happens to share more characters with the original. Cosine ranks them correctly here, but it still gives R3 0.68, which is far from zero for a sentence that says the opposite. This is why the judge prompt states that a high cosine alone is never enough to mark meaning as preserved.

### Stage 9 – Noise vs Quality Chart

![Stage 9: Version A quality vs input noise](screenshots/stage-09-noise-chart.png)

*Mean cosine similarity, Levenshtein similarity and judge score ÷ 5 for Version A, plotted against character noise (left) and word noise (right). The n per point and the texts included are printed under each x-tick.*

**What this shows:**
- **Character noise:** cosine stays almost flat (≈ 0.91 → 0.89), while the judge score falls from ≈ 0.93 to ≈ 0.47 and Levenshtein from ≈ 0.73 to ≈ 0.54. The translators silently "repair" misspelt words, so the topic survives while details are lost.
- **Word noise:** all three metrics fall sharply at 20 % (cosine ≈ 0.56, judge ≈ 0.45), because inserted or substituted words change the content itself.
- **Word noise at 40 %:** no data. t1–t3 were refused and t4 failed validation. The chart marks this region as "NO DATA" and does not interpolate across it.
- Each point averages **at most 4 texts** (13 valid experiments in total), so the curves show direction, not precise effect sizes.

### Stage 10 – Human Evaluation and Confusion Matrix

![Stage 10: confusion matrices for the judge and cosine vs human labels](screenshots/stage-10-confusion-matrix.png)

*Ten Version A outputs were labelled by a human ("was the meaning kept?") and compared with the judge's `meaning_preserved` field (left) and with cosine ≥ 0.85 (right). Cells list the row IDs.*

**What this shows:**

| Method | Accuracy | Precision | Recall | Errors |
|---|---:|---:|---:|---|
| Judge (`meaning_preserved`) | 0.60 | 0.667 | 0.40 | FN: H03, H05, H09 · FP: H10 |
| Cosine ≥ 0.85 | 0.50 | 0.50 | 0.60 | FP: H02, H08, H10 · FN: H05, H09 |

- The **judge is conservative.** It rejected three outputs that the human accepted: two word-noise texts (H05, H09) and one with a changed detail (H03). It also accepted one paraphrase that the human rejected (H10, judge score 5).
- **Cosine tracks topic, not facts.** All three false positives have cosine ≥ 0.86. Both false negatives are word-noise outputs that the human still considered faithful.
- Neither method clearly beats the other (6 vs 5 correct out of 10). With n = 10, one row moves accuracy by 10 percentage points. Details: [results/confusion.md](results/confusion.md).

**Sampling disclosure:** H01–H05 were all valid Version A rows available at the time, in an order shuffled with seed 42. H06–H10 were **selected manually** to cover t3, t4 and more noise conditions.

### Stage 11 – A/B Test

![Stage 11: A/B test design and paired data](screenshots/stage-11-ab-test-1.png)

*The hypotheses, test design and the first part of the paired data in [results/ab.md](results/ab.md). Pairs are matched on (text, noise, level), and only experiments valid in both versions are included.*

![Stage 11: A/B test results and conclusion](screenshots/stage-11-ab-test-2.png)

*The rest of the paired data, the results table and the written conclusion.*

**What this shows:** a one-sided paired permutation test (H1: B is better than A). It uses 10,000 random sign flips with seed 0; because n = 12, the exact p over all 4,096 sign patterns is reported as well.

| Metric | Mean A | Mean B | B − A | Effect size | p (exact) | Reject H0? |
|---|---:|---:|---:|---:|---:|:---:|
| Judge score | 3.000 | 2.833 | −0.167 | −0.15 | 0.781 | No |
| Cosine similarity | 0.790 | 0.779 | −0.011 | −0.07 | 0.648 | No |

**Conclusion:** there is **no statistically significant evidence that Version B is better than Version A.** The small negative differences are **not** evidence that B is worse. The test is one-sided, the effect sizes are negligible, and the paired differences point both ways (judge: 3 pairs favour B, 5 favour A, 4 are tied). With only 12 pairs drawn from 4 texts and one run per cell, this data cannot tell the two prompts apart.

---

## 4. Results and Key Insights

**Valid results per cell** (judge score 0–5; **R** = refused, **F** = failed validation):

| Version | Text | none | char 0.2 | char 0.4 | word 0.2 | word 0.4 |
|---|---|:-:|:-:|:-:|:-:|:-:|
| A | t1 | 5 | F | 3 | 3 | R |
| A | t2 | 5 | 4 | 2 | 3 | R |
| A | t3 | F | 1 | 2 | 1 | R |
| A | t4 | 4 | 4 | R | 2 | F |
| B | t1 | 3 | 3 | F | 4 | R |
| B | t2 | 4 | 3 | 2 | 2 | R |
| B | t3 | 5 | 1 | 3 | 3 | R |
| B | t4 | 4 | 3 | R | 2 | R |

| Measure | Version A | Version B |
|---|---:|---:|
| Valid / attempted | 13 / 20 | 14 / 20 |
| Refused | 4 | 5 |
| Failed validation | 3 | 1 |
| Mean judge score | 3.00 | 3.00 |
| `meaning_preserved` = true | 5 / 13 | 4 / 14 |

### Key insights

1. **Noise type matters more than noise level.** Character noise is largely repaired by the translators: cosine barely moves, but details and the judge score drop. Word noise changes the content, and every metric drops. Word noise at 40 % made the pipeline unusable, with refusals in 7 of 8 cells.
2. **Levenshtein and cosine measure different things, so they disagree.**
   - *Levenshtein* counts character edits. It punishes legitimate rewording, and since every round trip rewords, its values sit in a narrow, low band (about 0.42–0.86 for Version A). It can also reward a wrong sentence that happens to share characters with the original: in Stage 6, the negation-flipped R3 scores 0.76 against 0.73 for the faithful R1.
   - *Cosine* compares sentence embeddings. It is tolerant of rewording but blind to small factual changes: a flipped negation or a changed name barely shifts the embedding.
   - In the experiments: A t1 char 0.4 has **cosine 0.92 but Levenshtein 0.56**, a rewording that keeps the topic but was judged as losing meaning. A t4 word 0.2 has **cosine 0.54 but Levenshtein 0.69**, where the inserted noise words lowered the semantic similarity while much of the surface text survived. B t1 none shows the extreme case: **cosine 0.63, Levenshtein 0.10**.
3. **The structured prompt (B) mainly changed reliability, not quality.** It removed most Hebrew-step failures (A had 3 invalid rows, B had 1; for example, t3 with no noise went from F to 5). The mean judge score did not change, and B tended to "clean up" noisy input, which hides the noise rather than preserving it. B also had one more refused cell than A (5 vs 4).
4. **No automatic method matches human judgment well.** Judge accuracy was 0.60 and cosine accuracy 0.50 against 10 human labels.
5. **Evaluation dominates cost.** Of $0.416 in measured spend, the product calls (Version A translators, first attempt) cost 6.2 %. Testing cost 93.8 %: reruns, Version B, and mainly the Sonnet judge at $0.353.

---

## 5. Limitations and Lessons Learned

### Disclosure: failed, refused and repeated experiments
- **Attempted is not completed.** 20 experiments per version were attempted. Only valid results are stored in [results/A.csv](results/A.csv) and [results/B.csv](results/B.csv); every attempt is kept in [runs/log-A.jsonl](runs/log-A.jsonl), [runs/log-B.jsonl](runs/log-B.jsonl) and [runs/batches.jsonl](runs/batches.jsonl).
- **Refused:** word 0.4 (A: t1–t3; B: all 4 texts) and char 0.4 for t4 in both versions. Refusals were not always repeatable.
- **Failed validation:** A's Hebrew step produced bad output for t1 char 0.2 and t4 word 0.4, and refused for t3 none. B failed once (t1 char 0.4: a Chinese character in the English output). Three rows were moved to [results/invalid.csv](results/invalid.csv), with backups of the original CSVs kept in `results/*.csv.bak-*`.
- **Repeated runs:** 10 cells were rerun (A: 8, B: 2), with up to 3 attempts each. Four saved rows passed only on a later attempt (A: t1 none, t2 char 0.2, t3 char 0.4; B: t1 word 0.2). Saving the first valid attempt **biases results towards success**.
- **Judge tool use:** the judge received metrics precomputed by `judge_tools.py` and had no tool access, so it never ran the tool itself, although its prompt says "Run".
- **Usage gaps:** 16 calls (refusals and errors), one test call and the judge-agent session have no usage recorded, so the cost figures are lower bounds.

### Sample-size limits
4 source texts, one saved result per cell, 12 A/B pairs and 10 human labels (Version A only). All conclusions are directional.

### Lessons learned
- **Validate every step's output, not just the final result.** Without `langcheck.py`, refusals and wrong-script output would have been scored as poor translations.
- **Never rely on a single similarity metric.** Levenshtein and cosine fail in opposite directions, and both miss negation and name changes that matter most.
- **An LLM judge needs its own evaluation.** Checking it against human labels showed it is strict (recall 0.40), not the neutral reference it might appear to be.
- **Report every attempt.** Reruns and refusals are part of the result; hiding them would overstate reliability.
- **Not significant does not mean equal.** A larger sample with repeated runs per cell is needed before choosing between prompts.

---

## 6. Full Evaluation Report

The complete methodology, per-cell results, cost audit (10/90 analysis), limitations and next steps are in **[evals.md](evals.md)**.

Supporting reports: [results/ab.md](results/ab.md) · [results/confusion.md](results/confusion.md) · [results/version-A-summary.md](results/version-A-summary.md) · [runs/t1-loop.md](runs/t1-loop.md)

### Reproducing the reports (no API calls)

Requirements: Python 3.10+, [uv](https://github.com/astral-sh/uv) and the Claude Code CLI (needed only for live runs).

```bash
uv run judge_tools.py --self-test           # Stage 6 metric checks
python3 run_loop.py --version A --dry-run   # list the experiment grid without making calls
uv run plot.py --version A                  # Stage 9 chart
uv run confusion.py                         # Stage 10 confusion matrices
python3 ab_test.py                          # Stage 11 A/B test
```

Live experiments (`python3 run_loop.py --version A|B`) call the Claude API and incur cost.
