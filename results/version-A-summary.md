> **OUTDATED INTERMEDIATE REPORT (superseded).** Written on 2026-12-16 after the t1 and t2 runs only, before t3/t4, the stricter language check, the reruns and the human labels. Its counts, costs and statements (e.g. "t3 and t4 have not been run") are no longer current. **[evals.md](../evals.md) is the authoritative final report.** The original text is kept unchanged below as a historical record.

---

# Version A summary: t1 and t2

Sources: `results/A.csv` (5 rows) and `runs/log-A.jsonl` (74 lines), read on 2026-12-16.
No model calls were made to write this summary. Every number below comes from those two files.

**Setup**
- Chain: English → French → Hebrew → English.
- Translators: Haiku. Judge: Sonnet.
- Prompts: `versions/A/translator-*.md`, plus the shared `versions/judge.md` (there is no `versions/A/judge.md`).
- Noise: applied with seed 42, before the French step only.
- t3 and t4 have not been run.

## Final status of the 10 experiments

| Text | Noise | Level | Status | judge_score | meaning_preserved | cosine | levenshtein |
|---|---|---|---|---|---|---|---|
| t1 | none | 0.0 | **FAILED** | – | – | – | – |
| t1 | char | 0.2 | **FAILED** | – | – | – | – |
| t1 | char | 0.4 | OK | 3 | false | 0.9233 | 0.5593 |
| t1 | word | 0.2 | OK | 3 | false | 0.5949 | 0.5656 |
| t1 | word | 0.4 | **REFUSED** | – | – | – | – |
| t2 | none | 0.0 | OK | **5** | **true** | 0.8647 | 0.6323 |
| t2 | char | 0.2 | **FAILED** | – | – | – | – |
| t2 | char | 0.4 | OK | 2 | false | 0.8953 | 0.6299 |
| t2 | word | 0.2 | OK | 3 | false | 0.6194 | 0.5380 |
| t2 | word | 0.4 | **REFUSED** | – | – | – | – |

**Totals:** 5 succeeded, 3 failed, 2 were refused.

For the 5 that succeeded, the judge's own score always matched the count of true fields (`score_mismatch = false` every time).

## 1. Successful experiments (the 5 rows in `results/A.csv`)

| Text | Noise | Level | Score | Input tokens | Output tokens | Cost (USD) | Seconds | Judge's reason, shortened |
|---|---|---|---|---|---|---|---|---|
| t1 | char | 0.4 | 3 | 5,507 | 2,770 | 0.011965 | 46.87 | The future-work sentence changed meaning, and new content was added. |
| t1 | word | 0.2 | 3 | 5,463 | 4,447 | 0.012080 | 46.37 | The inserted noise words (broccoli, kangaroo…) were carried through, so the meaning is broken. |
| t2 | none | 0.0 | 5 | 5,154 | 1,463 | 0.011248 | 33.11 | All facts were kept; only small wording changes. |
| t2 | char | 0.4 | 2 | 5,271 | 2,221 | 0.011470 | 33.02 | Tuesday became Friday, "to competitors" was invented, and the payment-info line shifted. |
| t2 | word | 0.2 | 3 | 5,280 | 2,825 | 0.012751 | 35.42 | Made-up names appeared ("Broccoli Kangaroo Sandcastle"…). |
| | | | | **26,675** | **13,726** | **0.059514** | | |

**Before the language check existed:** the two t1 rows were run before the check was added. I checked their logged translations against it afterwards, and every step passes.

## 2. Failed experiments

The latest run of each experiment below failed. Each failed run's translations are kept in the log.

| Text | Noise | Level | Log lines | Failed at | Reason |
|---|---|---|---|---|---|
| t1 | none | 0.0 | 35–42 | Hebrew step | The output was Arabic, not Hebrew (0% Hebrew letters). |
| t1 | char | 0.2 | 37–45 | English step | The output was Hebrew, not English. The Hebrew step before it opened with an Arabic line and "Wait — I need to correct myself…" but was mostly Hebrew, so it passed the check. |
| t2 | char | 0.2 | 50–61 | Hebrew step | The output was Arabic, not Hebrew (0% Hebrew letters). |

**Earlier runs of t1 none 0.0 and t1 char 0.2:** the first runs (log lines 1–23 and 5–26) happened before the language check existed. Both had broken middle steps:
- t1 none 0.0: the Hebrew step produced an Arabic instruction, so the final text read "Verify the validity of this text."
- t1 char 0.2: the Hebrew and English steps returned French.

Both rows were saved and later removed from the CSV. A backup is in `results/A.csv.bak-20261216-141745`.

**Main failure reason:** at the French → Hebrew step, Haiku with the one-line version A prompt sometimes answers in Arabic, or returns the input untranslated. This happened in 5 of the 10 runs that reached the Hebrew step: t1 none twice, t1 char 0.2 twice, and t2 char 0.2 once.

## 3. Refused experiments

| Text | Noise | Level | Log lines | Attempts | Error from the CLI |
|---|---|---|---|---|---|
| t1 | word | 0.4 | 24–31 (first run) | 3 | `Haiku 5.5 can't help with this … [bio]`. This run happened before refusal detection existed, so it was logged as `FAILED` and retried twice. |
| t1 | word | 0.4 | 32–34 (second run) | 1 | `stop_reason: refusal`, `terminal_reason: api_error` … `[bio]` |
| t2 | word | 0.4 | 59–63 | 1 | `stop_reason: refusal`, `terminal_reason: api_error` … `[bio]` |

The safety filter refused the French step every time it got word noise at level 0.4 (2 of 2 texts). This looks like a false alarm caused by the strings of random replacement words.

## 4. Recorded token usage and cost

Recorded usage, totalled over every logged call (35 calls: 28 Haiku, 7 Sonnet):

| Group | Runs | Calls | Input tokens | Output tokens | Cost (USD) |
|---|---|---|---|---|---|
| Successful, saved in CSV | 5 | 20 | 26,675 | 13,726 | 0.059514 |
| Successful, later removed from CSV (first t1 none 0.0 and t1 char 0.2 runs) | 2 | 8 | 10,056 | 3,166 | 0.027308 |
| Failed the language check | 3 | 7 | 7,946 | 2,764 | 0.002565 |
| Refused | 3 | – | not recorded | not recorded | not recorded |
| **Total recorded** | **13** | **35** | **44,677** | **19,656** | **0.089388** |

**By model:**
- Haiku (translation): about $0.013875.
- Sonnet (judge): about $0.075514, roughly 84% of the total.
- A run that fails the language check never reaches the judge, which is why failed runs cost so little.

**Not included:**
- **Refused calls:** the script only records usage for calls that succeed, so the refused calls have no token or cost data. Their cost is unknown, not zero.
- **Setup test call:** one Haiku call made while checking the CLI output, before any experiments ($0.0001729 as reported by the CLI). It was not part of the experiment and is not in the log.

How the numbers are counted:
- Input tokens are uncached + cache-write + cache-read tokens.
- Costs are the CLI's `total_cost_usd`.

## 5. Observations

1. **The Hebrew step is the weak link in version A.** The bare "Translate … Output only the translation" prompt doesn't stop Haiku from answering in Arabic, commenting on the text, or passing it on untranslated. t1, an abstract about prompt injection, failed most often.
2. **Word noise at 0.4 can't be measured with this setup**, because it is refused every time.
3. **No noise-level trend can be read yet.** Only 5 valid rows exist, one per condition per text at most. The only full score is t2 with no noise. Every noisy row lost meaning, scoring 2 or 3.
4. **Similarity metrics and the judge disagree.** t1 char 0.4 had cosine 0.92, yet the judge found changed meaning and added content. Cosine alone is not a reliable sign of meaning.
