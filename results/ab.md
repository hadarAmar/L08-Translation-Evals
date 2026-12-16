# A/B test: version B vs. version A

**Sample size: n = 12 paired experiments.** Pairs are matched by (text, noise, level). Only experiments completed in both `results/A.csv` and `results/B.csv` are used.

- H0: version B is not better than version A (mean of B − A ≤ 0).
- H1: version B is better (mean of B − A > 0).
- Test: one-sided paired permutation test, 10,000 random sign flips, seed 0. p = (flipped means ≥ observed + 1) / (10,000 + 1).
- Check: with n = 12 there are only 2^12 = 4096 sign patterns, so the exact p over all of them is also reported.
- Effect size = mean difference / sample SD (n − 1) of the paired differences.

## Paired data

| Text | Noise | Level | judge A | judge B | judge B−A | cosine A | cosine B | cosine B−A |
|---|---|---|---|---|---|---|---|---|
| t1 | none | 0.0 | 5 | 3 | -2 | 0.9802 | 0.6302 | -0.3500 |
| t1 | word | 0.2 | 3 | 4 | +1 | 0.5949 | 0.9485 | +0.3536 |
| t2 | char | 0.2 | 4 | 3 | -1 | 0.9268 | 0.9100 | -0.0168 |
| t2 | char | 0.4 | 2 | 2 | +0 | 0.8953 | 0.8245 | -0.0708 |
| t2 | none | 0.0 | 5 | 4 | -1 | 0.8647 | 0.9077 | +0.0430 |
| t2 | word | 0.2 | 3 | 2 | -1 | 0.6194 | 0.6131 | -0.0063 |
| t3 | char | 0.2 | 1 | 1 | +0 | 0.8600 | 0.8891 | +0.0291 |
| t3 | char | 0.4 | 2 | 3 | +1 | 0.8632 | 0.7767 | -0.0865 |
| t3 | word | 0.2 | 1 | 3 | +2 | 0.5014 | 0.4355 | -0.0659 |
| t4 | char | 0.2 | 4 | 3 | -1 | 0.9418 | 0.9406 | -0.0012 |
| t4 | none | 0.0 | 4 | 4 | +0 | 0.8965 | 0.9487 | +0.0522 |
| t4 | word | 0.2 | 2 | 2 | +0 | 0.5355 | 0.5255 | -0.0100 |

## Results

| Metric | Mean A | Mean B | Mean diff (B−A) | SD of diffs | Effect size | p (10,000 flips) | p (exact) | Reject H0 at 0.05? |
|---|---|---|---|---|---|---|---|---|
| judge_score | 3.0000 | 2.8333 | -0.1667 | 1.1146 | -0.150 | 0.7785 | 0.7812 (3200/4096) | no |
| cosine_sim | 0.7900 | 0.7792 | -0.0108 | 0.1563 | -0.069 | 0.6470 | 0.6479 (2654/4096) | no |

## Conclusion

On 12 paired experiments, H0 cannot be rejected at p < 0.05 for either judge_score (B − A = -0.1667, p = 0.7785) or cosine_sim (B − A = -0.0108, p = 0.6470), so there is no statistically significant evidence that version B is better than version A.

**Limits.** n = 12 is too small for strong conclusions. With 12 pairs the smallest possible one-sided p is 1/4096 = 0.0002, reached only if every difference favours B. One pair can change the result. The 12 pairs come from only 4 source texts, they are the experiments that happened to complete in both versions (failed and refused runs are excluded), and each result is a single noisy run. Not rejecting H0 does not show that A and B are equal: it only means this data cannot tell them apart.
