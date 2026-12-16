# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "sentence-transformers",
#     "rapidfuzz",
# ]
# ///
"""Similarity metrics for judging translations.

  levenshtein_sim(a, b) = 1 - edit_distance / max(len(a), len(b))
  cosine_sim(a, b)      = dot product of normalized embeddings
                          (paraphrase-multilingual-MiniLM-L12-v2)
  cosine_dist(a, b)     = 1 - cosine_sim(a, b)

Usage:
  uv run judge_tools.py FILE_A FILE_B   # JSON with the three metrics
  uv run judge_tools.py --self-test     # sanity checks + table of test pairs
"""
import argparse
import json
import os
import sys
from functools import lru_cache

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

ORIG = "Dr. Cohen did not approve the budget for 2025, because the report arrived late."
R1 = "Dr. Cohen did not approve the 2025 budget because the report came late."
R3 = "Dr. Kahn approved the budget for 2025, although the report arrived late."


def levenshtein_sim(a: str, b: str) -> float:
    """1 - Levenshtein distance / length of the longer string. Two empty strings -> 1.0."""
    from rapidfuzz.distance import Levenshtein

    longest = max(len(a), len(b))
    if longest == 0:
        return 1.0
    return 1.0 - Levenshtein.distance(a, b) / longest


@lru_cache(maxsize=1)
def _model():
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL_NAME)


def cosine_sim(a: str, b: str) -> float:
    """Dot product of L2-normalized sentence embeddings."""
    emb = _model().encode([a, b], normalize_embeddings=True, convert_to_numpy=True)
    # clamp float error (identical texts can give 1.0000001 -> distance -0.0)
    return min(1.0, max(-1.0, float(emb[0] @ emb[1])))


def cosine_dist(a: str, b: str) -> float:
    return 1.0 - cosine_sim(a, b)


def compare(a: str, b: str) -> dict:
    cs = cosine_sim(a, b)
    return {
        "levenshtein_sim": round(levenshtein_sim(a, b), 4),
        "cosine_sim": round(cs, 4),
        "cosine_dist": round(1.0 - cs, 4),
    }


def self_test() -> int:
    failures = []

    def check(name, cond):
        print(f"  [{'PASS' if cond else 'FAIL'}] {name}")
        if not cond:
            failures.append(name)

    print("Sanity checks")
    check("levenshtein: identical -> 1.0", levenshtein_sim(ORIG, ORIG) == 1.0)
    check("levenshtein: both empty -> 1.0", levenshtein_sim("", "") == 1.0)
    check("levenshtein: 'abc' vs 'xyz' -> 0.0", levenshtein_sim("abc", "xyz") == 0.0)
    check("levenshtein: 'kitten' vs 'sitting' -> 1 - 3/7",
          abs(levenshtein_sim("kitten", "sitting") - (1 - 3 / 7)) < 1e-9)
    check("levenshtein: symmetric", levenshtein_sim(ORIG, R3) == levenshtein_sim(R3, ORIG))
    check("cosine: identical ~ 1.0", abs(cosine_sim(ORIG, ORIG) - 1.0) < 1e-4)
    check("cosine: symmetric", abs(cosine_sim(ORIG, R1) - cosine_sim(R1, ORIG)) < 1e-5)
    check("cosine_dist = 1 - cosine_sim",
          abs(cosine_dist(ORIG, R1) - (1 - cosine_sim(ORIG, R1))) < 1e-6)
    check("cosine: unrelated sentence scores lower than paraphrase",
          cosine_sim(ORIG, "Penguins enjoy swimming in cold water.") < cosine_sim(ORIG, R1))

    print("\nTest pairs")
    pairs = [("ORIG vs ORIG", ORIG, ORIG), ("ORIG vs R1", ORIG, R1),
             ("ORIG vs R3", ORIG, R3), ("R1 vs R3", R1, R3)]
    header = f"  {'pair':<14}{'levenshtein_sim':>17}{'cosine_sim':>12}{'cosine_dist':>13}"
    print(header)
    print("  " + "-" * (len(header) - 2))
    for name, a, b in pairs:
        m = compare(a, b)
        print(f"  {name:<14}{m['levenshtein_sim']:>17.4f}{m['cosine_sim']:>12.4f}{m['cosine_dist']:>13.4f}")
    print("\n  ORIG: " + ORIG + "\n  R1:   " + R1 + "\n  R3:   " + R3)

    print(f"\n{'All checks passed.' if not failures else f'{len(failures)} check(s) failed.'}")
    return 1 if failures else 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Compare two text files with similarity metrics.")
    p.add_argument("file_a", nargs="?")
    p.add_argument("file_b", nargs="?")
    p.add_argument("--self-test", action="store_true", help="run sanity checks and the test-pair table")
    args = p.parse_args(argv)

    if args.self_test:
        return self_test()
    if not (args.file_a and args.file_b):
        p.error("give FILE_A and FILE_B, or --self-test")
    with open(args.file_a, encoding="utf-8") as f:
        a = f.read().strip()
    with open(args.file_b, encoding="utf-8") as f:
        b = f.read().strip()
    print(json.dumps(compare(a, b), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
