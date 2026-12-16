# Confusion matrices: version A (n=10)

Truth is `human_kept` from `results/human.csv`, used exactly as recorded. Positive class = meaning preserved. Rows are linked through `results/human-key.csv` to `results/A.csv`.

**Sampling:** H01–H05 were all 5 valid A experiments at the time (t1, t2), in an order shuffled with seed 42; H06–H10 were selected manually from the remaining valid A rows to add t3 and t4 and a mix of noise conditions (no valid word 0.4 row existed). No seed-based random sampling of rows was used.

**Sample size: n=10.** This is far too small for strong conclusions: one row moves accuracy by 10 percentage points.

## Per-row data

| ID | Experiment | Human kept | Judge meaning_preserved | cosine_sim | cosine >= 0.85 |
|---|---|---|---|---|---|
| H01 | t2 none 0.0 | yes | true | 0.8647 | yes |
| H02 | t1 char 0.4 | no | false | 0.9233 | yes |
| H03 | t2 char 0.4 | yes | false | 0.8953 | yes |
| H04 | t2 word 0.2 | no | false | 0.6194 | no |
| H05 | t1 word 0.2 | yes | false | 0.5949 | no |
| H06 | t3 word 0.2 | no | false | 0.5014 | no |
| H07 | t4 char 0.2 | yes | true | 0.9418 | yes |
| H08 | t3 char 0.4 | no | false | 0.8632 | yes |
| H09 | t4 word 0.2 | yes | false | 0.5355 | no |
| H10 | t1 none 0.0 | no | true | 0.9802 | yes |

## Judge (meaning_preserved)

| | Predicted: kept | Predicted: not kept |
|---|---|---|
| **Human: kept** | TP = 2 (H01, H07) | FN = 3 (H03, H05, H09) |
| **Human: not kept** | FP = 1 (H10) | TN = 4 (H02, H04, H06, H08) |

- Accuracy = (TP+TN)/n = (2+4)/10 = 0.600
- Precision = TP/(TP+FP) = 2/3 = 0.667
- Recall = TP/(TP+FN) = 2/5 = 0.400

## Cosine (cosine_sim >= 0.85)

| | Predicted: kept | Predicted: not kept |
|---|---|---|
| **Human: kept** | TP = 3 (H01, H03, H07) | FN = 2 (H05, H09) |
| **Human: not kept** | FP = 3 (H02, H08, H10) | TN = 2 (H04, H06) |

- Accuracy = (TP+TN)/n = (3+2)/10 = 0.500
- Precision = TP/(TP+FP) = 3/6 = 0.500
- Recall = TP/(TP+FN) = 3/5 = 0.600

## Which method agrees more with the human labels?

Judge (meaning_preserved) agrees on 6 of 10 rows, against 5 for Cosine (cosine_sim >= 0.85): a gap of 1 row, which is too small to call one method better. The error types differ:
- **Judge (meaning_preserved):** precision 0.667, recall 0.400. It called 3 of 10 rows *kept*; 2 of those were kept by the humans. It found 2 of the 5 rows the humans kept.
- **Cosine (cosine_sim >= 0.85):** precision 0.500, recall 0.600. It called 6 of 10 rows *kept*; 3 of those were kept by the humans. It found 3 of the 5 rows the humans kept.
- Judge (meaning_preserved) is the stricter method: it says *kept* less often, so it makes fewer false positives and more false negatives.

## False positives and false negatives

- **False positive (FP):** the method says *meaning preserved*, the human says no.
- **False negative (FN):** the method says *not preserved*, the human says yes.

- Judge (meaning_preserved), FP: **H10** (t1 none 0.0). Human: no. Judge meaning_preserved: true. cosine: 0.9802.
- Judge (meaning_preserved), FN: **H03** (t2 char 0.4). Human: yes. Judge meaning_preserved: false. cosine: 0.8953.
- Judge (meaning_preserved), FN: **H05** (t1 word 0.2). Human: yes. Judge meaning_preserved: false. cosine: 0.5949.
- Judge (meaning_preserved), FN: **H09** (t4 word 0.2). Human: yes. Judge meaning_preserved: false. cosine: 0.5355.
- Cosine (cosine_sim >= 0.85), FP: **H02** (t1 char 0.4). Human: no. Judge meaning_preserved: false. cosine: 0.9233.
- Cosine (cosine_sim >= 0.85), FP: **H08** (t3 char 0.4). Human: no. Judge meaning_preserved: false. cosine: 0.8632.
- Cosine (cosine_sim >= 0.85), FP: **H10** (t1 none 0.0). Human: no. Judge meaning_preserved: true. cosine: 0.9802.
- Cosine (cosine_sim >= 0.85), FN: **H05** (t1 word 0.2). Human: yes. Judge meaning_preserved: false. cosine: 0.5949.
- Cosine (cosine_sim >= 0.85), FN: **H09** (t4 word 0.2). Human: yes. Judge meaning_preserved: false. cosine: 0.5355.

Reading these rows: cosine compares sentence embeddings, which capture overall topic and gist, so a text about the same subject with changed details can still score high (an FP), while inserted noise words can push it low even when a reader still finds the core meaning (an FN). The judge applies a strict fact-by-fact standard, so it produces FNs when humans tolerate small changes, and an FP when it accepts a text the human found changed.

## Limits

**n=10 is too small for strong conclusions.** One row changes accuracy by 10 percentage points, and no cell holds more than 4 rows. The 0.85 cosine threshold was fixed in advance and not tuned on these rows. The rows come from 4 source texts and version A only, and the failed and refused experiments are not included, so these rows are not a random sample of all outputs.
