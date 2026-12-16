# Round-trip translation evals: A vs. B

All 20 experiments per version were **attempted, not all completed**: **valid A 13/20, B 14/20**, the rest refused or invalid. CSVs hold only valid completed results; logs keep all attempts: [A.csv](results/A.csv), [B.csv](results/B.csv), [invalid.csv](results/invalid.csv), [log-A](runs/log-A.jsonl), [log-B](runs/log-B.jsonl), [batches](runs/batches.jsonl).

## 1. Setup
- EN → FR → HE → EN, one **Haiku** call per step ([run_loop.py](run_loop.py), [run_remaining.py](run_remaining.py)).
- **Sonnet** judge ([judge.md](versions/judge.md)) gets only the original, the final English and metrics precomputed locally by [judge_tools.py](judge_tools.py). With no tools, it never ran the tool itself (its prompt still says "Run"). Score = true checks of 5.
- Prompts [A](versions/A) one-line, [B](versions/B) structured (Hebrew script forced). Texts [t1–t4](texts); noise none, char/word 0.2/0.4 ([noise.py](noise.py), seed 42, before FR).
- [langcheck.py](langcheck.py) rejects wrong-script, tagged or meta output. **10 cells were rerun** (A 8, B 2, up to 3 tries); 4 saved rows passed only on a later try (A t1 none, t2 char .2, t3 char .4; B t1 word .2), favouring successes.

## 2. Results
| Judge (R refused, F invalid) | none | char .2 | char .4 | word .2 | word .4 |
|---|---|---|---|---|---|
| **A** t1/t2/t3/t4 | 5/5/F/4 | F/4/1/4 | 3/2/2/R | 3/3/1/2 | R/R/R/F |
| **B** t1/t2/t3/t4 | 3/4/5/4 | 3/3/1/3 | F/2/3/R | 4/2/3/2 | R/R/R/R |

- Means: judge A 3.00, B 3.00; meaning_preserved A 5/13, B 4/14.
- [ab.md](results/ab.md), **12 pairs**: judge B − A = −0.17 (p = 0.78); cosine −0.011 (p = 0.65). **H0 not rejected.**
- [noise-A.png](results/noise-A.png): judge falls with both noise types; cosine only with word noise.

## 3. Metric limitations
10 human labels on A ([confusion.md](results/confusion.md), [png](results/confusion.png); 4 texts, 5 yes / 5 no). H01–H05: all valid rows then, order shuffled with seed 42; H06–H10 picked manually.

| | Accuracy | Precision | Recall | Errors |
|---|---|---|---|---|
| Judge | 0.60 | 0.667 | 0.40 | FN H03, H05, H09 · FP H10 |
| Cosine ≥ 0.85 | 0.50 | 0.50 | 0.60 | FP H02, H08, H10 · FN H05, H09 |

- **Judge:** strict; missed noise-word texts (H05, H09) and a changed detail (H03) humans accepted; passed a paraphrase they rejected (H10, score 5).
- **Cosine:** tracks topic, not facts (FPs ≥ 0.86; FNs are word-noise texts).
- **Levenshtein:** penalises rewording; values sit in a narrow band.

## 4. 10/90 audit (from the logs)
| Calls | n | Input | Output | USD |
|---|---|---|---|---|
| **Product:** A translators, 1st try | 46 | 53,476 | 30,712 | 0.025830 |
| Testing: A reruns | 18 | 21,282 | 10,203 | 0.007739 |
| Testing: B translators | 52 | 67,271 | 33,578 | 0.029314 |
| Testing: judge (A 17, B 15) | 32 | 60,742 | 19,422 | 0.352937 |
| **Testing total** | **102** | **149,295** | **63,203** | **0.389989** |
| **Total** | **148** | **202,771** | **93,915** | **0.415819** |

Product 6.2% of cost, testing 93.8%. A: 64 Haiku + 17 Sonnet ($0.219979); B: 52 + 15 ($0.195840). **No usage recorded** for 16 calls (6 product, 10 testing; refusals/errors), a test call ($0.0001729) or the judge-agent session.

## 5. Limitations
- **Refused:** word 0.4 (B 4/4 texts, A 3/4); char 0.4 for t4 in both. Not always repeatable.
- **Invalid:** A's Hebrew step failed (t1 char 0.2, t4 word 0.4) or refused (t3 none); B's once (t1 char 0.4). 3 rows moved to [invalid.csv](results/invalid.csv) (backups [A](results/A.csv.bak-20261216-145439), [B](results/B.csv.bak-20261216-145439)).
- **Sample:** 4 texts, 10 human labels (A only), one saved result per cell, 12 pairs.

## 6. Main findings
- **B is not better than A** on either metric (section 2).
- B fixed most Hebrew-step failures (t3 none: 5) but cleans noisy input; more refused cells (5 vs. 4).
- Neither metric matches humans clearly better (6 vs. 5 of 10).

## 7. Next steps
1. Run every cell 3+ times, reporting all tries.
2. Drop word 0.4 or change its noise words.
3. Label more rows, including B.
4. Log model ID and usage for every call.
