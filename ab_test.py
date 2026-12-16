"""A/B test: does version B beat version A? (paired permutation test, stdlib only)

Pairs rows of results/A.csv and results/B.csv by (text, noise, level).
H0: B is not better than A.  H1: B is better (mean of B - A > 0).
One-sided paired permutation test: 10,000 random sign flips of the paired
differences, seed 0. p = (count of flipped means >= observed + 1) / (10,000 + 1).
With n pairs there are only 2**n distinct sign patterns, so the exact p over all
patterns is computed too, as a check on the random estimate.
Effect size = mean difference / sample SD (n-1) of the paired differences.
Reads only; writes results/ab.md.  Usage: python3 ab_test.py
"""
import csv
import itertools
import random
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
METRICS = ["judge_score", "cosine_sim"]
N_PERM, SEED, ALPHA = 10_000, 0, 0.05
MIN_PAIRS, MAX_EXACT = 5, 20  # refuse fewer pairs; exact enumeration up to 2**20
EPS = 1e-12  # float tolerance when comparing a flipped mean with the observed one


def load(name):
    with open(RES / name, encoding="utf-8") as f:
        return {(r["text"], r["noise"], float(r["level"])): r for r in csv.DictReader(f)}


def perm_test(diffs, rng):
    obs = statistics.mean(diffs)
    hits = sum(statistics.mean(d * rng.choice((1, -1)) for d in diffs) >= obs - EPS
               for _ in range(N_PERM))
    exact_hits = sum(statistics.mean(d * s for d, s in zip(diffs, signs)) >= obs - EPS
                     for signs in itertools.product((1, -1), repeat=len(diffs)))
    return (hits + 1) / (N_PERM + 1), exact_hits / 2 ** len(diffs), exact_hits


def main():
    a, b = load("A.csv"), load("B.csv")
    keys = sorted(a.keys() & b.keys())
    if len(keys) < MIN_PAIRS or len(keys) > MAX_EXACT:
        sys.exit(f"need {MIN_PAIRS}-{MAX_EXACT} pairs, found {len(keys)}: {keys}")
    n_texts = len({k[0] for k in keys})
    rng = random.Random(SEED)
    out = ["# A/B test: version B vs. version A\n",
           f"**Sample size: n = {len(keys)} paired experiments.** Pairs are matched by "
           "(text, noise, level). Only experiments completed in both `results/A.csv` and "
           "`results/B.csv` are used.\n",
           "- H0: version B is not better than version A (mean of B − A ≤ 0).",
           "- H1: version B is better (mean of B − A > 0).",
           f"- Test: one-sided paired permutation test, {N_PERM:,} random sign flips, seed {SEED}. "
           f"p = (flipped means ≥ observed + 1) / ({N_PERM:,} + 1).",
           f"- Check: with n = {len(keys)} there are only 2^{len(keys)} = {2 ** len(keys)} "
           "sign patterns, so the exact p over all of them is also reported.",
           "- Effect size = mean difference / sample SD (n − 1) of the paired differences.\n",
           "## Paired data\n",
           "| Text | Noise | Level | judge A | judge B | judge B−A | cosine A | cosine B | cosine B−A |",
           "|---|---|---|---|---|---|---|---|---|"]
    for k in keys:
        ja, jb = int(a[k]["judge_score"]), int(b[k]["judge_score"])
        ca, cb = float(a[k]["cosine_sim"]), float(b[k]["cosine_sim"])
        out.append(f"| {k[0]} | {k[1]} | {k[2]} | {ja} | {jb} | {jb - ja:+d} | "
                   f"{ca:.4f} | {cb:.4f} | {cb - ca:+.4f} |")
    out += ["\n## Results\n",
            "| Metric | Mean A | Mean B | Mean diff (B−A) | SD of diffs | Effect size | "
            "p (10,000 flips) | p (exact) | Reject H0 at 0.05? |",
            "|---|---|---|---|---|---|---|---|---|"]
    summary = []
    for m in METRICS:
        va = [float(a[k][m]) for k in keys]
        vb = [float(b[k][m]) for k in keys]
        diffs = [y - x for x, y in zip(va, vb)]
        mean_d, sd = statistics.mean(diffs), statistics.stdev(diffs)
        effect = mean_d / sd if sd > 0 else None
        p, p_exact, hits = perm_test(diffs, rng)
        reject = p < ALPHA
        summary.append((m, mean_d, p, p_exact, hits, reject))
        out.append(f"| {m} | {statistics.mean(va):.4f} | {statistics.mean(vb):.4f} | "
                   f"{mean_d:+.4f} | {sd:.4f} | "
                   f"{'undefined (SD = 0)' if effect is None else f'{effect:+.3f}'} | "
                   f"{p:.4f} | {p_exact:.4f} ({hits}/{2 ** len(keys)}) | "
                   f"{'yes' if reject else 'no'} |")
        print(f"{m}: meanA={statistics.mean(va):.4f} meanB={statistics.mean(vb):.4f} "
              f"diff={mean_d:+.4f} sd={sd:.4f} effect={effect} p={p:.4f} exact={p_exact:.4f}")
    out.append("\n## Conclusion\n")
    parts = [f"{m} (B − A = {mean_d:+.4f}, p = {p:.4f})" for m, mean_d, p, _, _, _ in summary]
    rejected = [m for m, _, _, _, _, reject in summary if reject]
    if not rejected:
        out.append(f"On {len(keys)} paired experiments, H0 cannot be rejected at p < 0.05 for "
                   f"either {parts[0]} or {parts[1]}, so there is no statistically significant "
                   "evidence that version B is better than version A.")
    else:
        out.append(f"On {len(keys)} paired experiments, H0 is rejected at p < 0.05 for "
                   f"{' and '.join(rejected)} ({'; '.join(parts)}).")
    out += [f"\n**Limits.** n = {len(keys)} is too small for strong conclusions. With {len(keys)} "
            f"pairs the smallest possible one-sided p is 1/{2 ** len(keys)} = "
            f"{1 / 2 ** len(keys):.4f}, reached only if every difference favours B. One pair can "
            f"change the result. The {len(keys)} pairs come from only {n_texts} source texts, they are the "
            "experiments that happened to complete in both versions (failed and refused runs "
            "are excluded), and each result is a single noisy run. Not rejecting H0 does not "
            "show that A and B are equal: it only means this data cannot tell them apart."]
    (RES / "ab.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"saved {RES / 'ab.md'}")


if __name__ == "__main__":
    main()
