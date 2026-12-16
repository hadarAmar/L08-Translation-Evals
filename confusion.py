# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Confusion matrices: automatic methods vs. human labels (version A).

Truth = human_kept (yes/no, used exactly as recorded). Positive = meaning preserved.
  1. Judge:  meaning_preserved (true/false) from results/A.csv
  2. Cosine: cosine_sim >= 0.85 from results/A.csv
Reads only; writes results/confusion.md and results/confusion.png.
Usage: uv run confusion.py
"""
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
COS_T = 0.85
LABEL = {"yes": True, "no": False}
BOOL = {"True": True, "False": False}


def load():
    human = list(csv.DictReader(open(RES / "human.csv", encoding="utf-8")))
    key = {r["id"]: r for r in csv.DictReader(open(RES / "human-key.csv", encoding="utf-8"))}
    res = {(r["text"], r["noise"], float(r["level"])): r
           for r in csv.DictReader(open(RES / "A.csv", encoding="utf-8"))}
    rows = []
    for h in human:
        if h["human_kept"] not in LABEL:  # never coerce or guess a label
            sys.exit(f"{h['id']}: invalid human_kept {h['human_kept']!r}")
        k = key.get(h["id"])
        if k is None:
            sys.exit(f"{h['id']}: not in human-key.csv")
        r = res.get((k["text"], k["noise"], float(k["level"])))
        if r is None:
            sys.exit(f"{h['id']}: no matching row in A.csv")
        rows.append({"id": h["id"], "exp": f"{k['text']} {k['noise']} {k['level']}",
                     "human": LABEL[h["human_kept"]], "judge": BOOL[r["meaning_preserved"]],
                     "cos": float(r["cosine_sim"])})
    return rows


def matrix(rows, pred):
    cells = {"TP": [], "FP": [], "FN": [], "TN": []}
    for r in rows:
        p, t = pred(r), r["human"]
        cells[("T" if p == t else "F") + ("P" if p else "N")].append(r["id"])
    tp, fp, fn, tn = (len(cells[c]) for c in ("TP", "FP", "FN", "TN"))
    n = tp + fp + fn + tn
    assert n == len(rows)
    assert tp + fn == sum(r["human"] for r in rows)        # all human "yes"
    assert tp + fp == sum(bool(pred(r)) for r in rows)      # all predicted "yes"
    div = lambda a, b: a / b if b else None                 # undefined, never invented
    return {"cells": cells, "TP": tp, "FP": fp, "FN": fn, "TN": tn, "n": n,
            "accuracy": div(tp + tn, n), "precision": div(tp, tp + fp),
            "recall": div(tp, tp + fn)}


def fmt(x):
    return "undefined (0/0)" if x is None else f"{x:.3f}"


def plot(results, n):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.8))
    for ax, (name, m) in zip(axes, results.items()):
        grid = [["TP", "FN"], ["FP", "TN"]]
        ax.imshow([[m[c] for c in row] for row in grid], cmap="Blues", vmin=0, vmax=n)
        for i, row in enumerate(grid):
            for j, c in enumerate(row):
                dark = m[c] > n / 2
                ax.text(j, i, f"{c} = {m[c]}\n{', '.join(m['cells'][c]) or '–'}",
                        ha="center", va="center", fontsize=11,
                        color="white" if dark else "#191919")
        ax.set_xticks([0, 1], ["Predicted: kept", "Predicted: not kept"])
        ax.set_yticks([0, 1], ["Human: kept", "Human: not kept"])
        ax.set_title(f"{name}\naccuracy {fmt(m['accuracy'])} · precision {fmt(m['precision'])}"
                     f" · recall {fmt(m['recall'])}", fontsize=10, color="#191919")
    fig.suptitle(f"Version A: automatic methods vs. human labels (n={n}, too small "
                 "for strong conclusions)", fontsize=12, color="#191919")
    fig.tight_layout()
    fig.savefig(RES / "confusion.png", dpi=150, facecolor="white")


def explain(rows, results, n):
    by_id = {r["id"]: r for r in rows}
    (jn, j), (cn, c) = results.items()
    out = ["\n## Which method agrees more with the human labels?\n"]
    agree = {nm: m["TP"] + m["TN"] for nm, m in results.items()}
    if agree[jn] == agree[cn]:
        out.append(f"Neither by accuracy: both agree with the humans on {agree[jn]} of {n} rows "
                   f"({fmt(j['accuracy'])}), but they make different mistakes:")
    else:
        best, other = (jn, cn) if agree[jn] > agree[cn] else (cn, jn)
        gap = agree[best] - agree[other]
        out.append(f"{best} agrees on {agree[best]} of {n} rows, against {agree[other]} for "
                   f"{other}: a gap of {gap} row{'s' if gap != 1 else ''}, which is too small "
                   "to call one method better. The error types differ:")
    yes = j["TP"] + j["FN"]
    for nm, m in results.items():
        said = m["TP"] + m["FP"]
        out.append(f"- **{nm}:** precision {fmt(m['precision'])}, recall {fmt(m['recall'])}. "
                   f"It called {said} of {n} rows *kept*; {m['TP']} of those were kept by the "
                   f"humans. It found {m['TP']} of the {yes} rows the humans kept.")
    strict = jn if j["TP"] + j["FP"] < c["TP"] + c["FP"] else cn
    if j["TP"] + j["FP"] != c["TP"] + c["FP"]:
        out.append(f"- {strict} is the stricter method: it says *kept* less often, so it makes "
                   "fewer false positives and more false negatives.")
    out += ["\n## False positives and false negatives\n",
            "- **False positive (FP):** the method says *meaning preserved*, the human says no.",
            "- **False negative (FN):** the method says *not preserved*, the human says yes.\n"]
    for name, m in results.items():
        for kind in ("FP", "FN"):
            for i in m["cells"][kind]:
                r = by_id[i]
                out.append(f"- {name}, {kind}: **{i}** ({r['exp']}). Human: "
                           f"{'yes' if r['human'] else 'no'}. Judge meaning_preserved: "
                           f"{str(r['judge']).lower()}. cosine: {r['cos']:.4f}.")
    out += ["\nReading these rows: cosine compares sentence embeddings, which capture overall "
            "topic and gist, so a text about the same subject with changed details can still "
            "score high (an FP), while inserted noise words can push it low even when a reader "
            "still finds the core meaning (an FN). The judge applies a strict fact-by-fact "
            "standard, so it produces FNs when humans tolerate small changes, and an FP when "
            "it accepts a text the human found changed."]
    biggest = max(m[c_] for m in results.values() for c_ in ("TP", "FP", "FN", "TN"))
    n_texts = len({r["exp"].split()[0] for r in rows})
    out.append(f"\n## Limits\n\n**n={n} is too small for strong conclusions.** One row changes "
               f"accuracy by {100 / n:.0f} percentage points, and no cell holds more than "
               f"{biggest} rows. The 0.85 cosine threshold was fixed in advance and not tuned on "
               f"these rows. The rows come from {n_texts} source texts and version A only, and "
               "the failed and refused experiments are not included, so these rows are not a "
               "random sample of all outputs.")
    return out


def main():
    rows = load()
    n = len(rows)
    results = {"Judge (meaning_preserved)": matrix(rows, lambda r: r["judge"]),
               f"Cosine (cosine_sim >= {COS_T})": matrix(rows, lambda r: r["cos"] >= COS_T)}
    plot(results, n)
    out = [f"# Confusion matrices: version A (n={n})\n",
           "Truth is `human_kept` from `results/human.csv`, used exactly as recorded. "
           "Positive class = meaning preserved. Rows are linked through `results/human-key.csv` "
           "to `results/A.csv`.\n",
           "**Sampling:** H01–H05 were all 5 valid A experiments at the time (t1, t2), in an "
           "order shuffled with seed 42; H06–H10 were selected manually from the remaining valid A rows to add t3 "
           "and t4 and a mix of noise conditions (no valid word 0.4 row existed). No seed-based "
           "random sampling of rows was used.\n",
           f"**Sample size: n={n}.** This is far too small for strong conclusions: one row "
           f"moves accuracy by {100 / n:.0f} percentage points.\n",
           "## Per-row data\n", "| ID | Experiment | Human kept | Judge meaning_preserved | "
           f"cosine_sim | cosine >= {COS_T} |", "|---|---|---|---|---|---|"]
    out += [f"| {r['id']} | {r['exp']} | {'yes' if r['human'] else 'no'} | "
            f"{str(r['judge']).lower()} | {r['cos']:.4f} | {'yes' if r['cos'] >= COS_T else 'no'} |"
            for r in rows]
    for name, m in results.items():
        c = m["cells"]
        out += [f"\n## {name}\n", "| | Predicted: kept | Predicted: not kept |", "|---|---|---|",
                f"| **Human: kept** | TP = {m['TP']} ({', '.join(c['TP']) or '–'}) | "
                f"FN = {m['FN']} ({', '.join(c['FN']) or '–'}) |",
                f"| **Human: not kept** | FP = {m['FP']} ({', '.join(c['FP']) or '–'}) | "
                f"TN = {m['TN']} ({', '.join(c['TN']) or '–'}) |", "",
                f"- Accuracy = (TP+TN)/n = ({m['TP']}+{m['TN']})/{m['n']} = {fmt(m['accuracy'])}",
                f"- Precision = TP/(TP+FP) = {m['TP']}/{m['TP'] + m['FP']} = {fmt(m['precision'])}",
                f"- Recall = TP/(TP+FN) = {m['TP']}/{m['TP'] + m['FN']} = {fmt(m['recall'])}"]
    out += explain(rows, results, n)
    (RES / "confusion.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    for name, m in results.items():
        print(name, {k: m[k] for k in ("TP", "FP", "FN", "TN")},
              "acc", fmt(m["accuracy"]), "prec", fmt(m["precision"]), "rec", fmt(m["recall"]))


if __name__ == "__main__":
    main()
