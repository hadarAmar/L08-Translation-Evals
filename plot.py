# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Plot noise level vs. score for one version from results/<V>.csv.

Only rows in the CSV are used (the runner writes only completed, validated
experiments). Points are means over the texts available for that condition.
Missing conditions are marked, never filled; lines join only neighbouring
levels that both have data.

Usage: uv run plot.py [--version A]
"""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
LEVELS = [0.0, 0.2, 0.4]
METRICS = [  # (column, label, colour, marker, x offset so markers don't hide each other)
    ("cosine_sim", "cosine_sim", "#257de0", "o", -0.008),
    ("levenshtein_sim", "levenshtein_sim", "#f47230", "s", 0.0),
    ("judge", "judge_score / 5", "#00b894", "^", 0.008),
]
INK, INK2 = "#191919", "#666666"


def load(version):
    data = defaultdict(list)  # (noise, level) -> list of row dicts
    with open(HERE / f"results/{version}.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            r["judge"] = int(r["judge_score"]) / 5
            data[(r["noise"], float(r["level"]))].append(r)
    return data


def last_status(version):
    """Latest outcome per condition from the log, used only to label gaps."""
    status, path = {}, HERE / f"runs/log-{version}.jsonl"
    if path.exists():
        for line in open(path, encoding="utf-8"):
            r = json.loads(line)
            if r["step"] in ("FAILED", "REFUSED", "judge"):
                key = (r["noise"], r["level"])
                s = {"judge": "ok"}.get(r["step"], r["step"].lower())
                status.setdefault(key, {})[r["text"]] = s
    return status


def panel(ax, noise, data, status):
    rows = {lv: data.get(("none" if lv == 0 else noise, lv), []) for lv in LEVELS}
    for col, label, colour, marker, dx in METRICS:
        pts = {lv: sum(float(r[col]) for r in rs) / len(rs) for lv, rs in rows.items() if rs}
        for a, b in zip(LEVELS, LEVELS[1:]):  # join neighbours only, never across a gap
            if a in pts and b in pts:
                ax.plot([a * 100 + dx * 100, b * 100 + dx * 100], [pts[a], pts[b]],
                        color=colour, lw=2, zorder=2)
        ax.plot([lv * 100 + dx * 100 for lv in pts], list(pts.values()), marker,
                color=colour, ms=10 if marker == "^" else 8, mec="white", mew=2, ls="none", label=label, zorder=3)
    for lv, rs in rows.items():
        x = lv * 100
        if rs:
            names = ",".join(sorted(r["text"] for r in rs))
            ax.text(x, -0.13, f"n={len(rs)} ({names})", ha="center", va="top",
                    fontsize=8, color=INK2, transform=ax.get_xaxis_transform(), clip_on=False)
        else:
            why = status.get((noise, lv), {})
            reason = ", ".join(f"{t} {s}" for t, s in sorted(why.items())) or "not run"
            ax.axvspan(x - 4, x + 4, color="#e6e6e6", hatch="//", ec="#b3b3b3", lw=0, zorder=0)
            ax.text(x, 0.5, f"NO DATA\n{reason}", ha="center", va="center", fontsize=8,
                    color=INK, rotation=90, zorder=1)
            ax.text(x, -0.13, "n=0", ha="center", va="top", fontsize=8, color=INK2,
                    transform=ax.get_xaxis_transform(), clip_on=False)
    ax.set_title(f"{noise.capitalize()} noise", color=INK, fontsize=12, loc="left")
    ax.set_xlim(-6, 46)
    ax.set_ylim(0, 1.02)
    ax.set_xticks([0, 10, 20, 30, 40], ["0%", "10%", "20%", "30%", "40%"])
    ax.set_xlabel("Noise level (share of letters / words corrupted)", color=INK, labelpad=22)
    ax.grid(axis="y", color="#ececec", lw=1)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=INK2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="A")
    v = ap.parse_args().version
    data, status = load(v), last_status(v)
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.2), sharey=True)
    for ax, noise in zip(axes, ("char", "word")):
        panel(ax, noise, data, status)
    axes[0].set_ylabel("Score (0–1)", color=INK)
    n_rows = sum(len(r) for r in data.values())
    max_n = max(len(r) for r in data.values())
    fig.suptitle(f"Version {v}: round-trip translation quality vs. input noise",
                 x=0.06, ha="left", fontsize=14, color=INK)
    fig.text(0.06, 0.885, f"Mean over available texts. SMALL SAMPLE: {n_rows} valid experiments, "
             f"at most {max_n} texts per point. 0% point is shared (no-noise run). "
             "Gaps are not interpolated.", fontsize=9, color=INK2)
    axes[0].legend(loc="lower left", frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0.02, 1, 0.87))
    out = HERE / f"results/noise-{v}.png"
    fig.savefig(out, dpi=150, facecolor="white")
    print(f"saved {out}")


if __name__ == "__main__":
    main()
