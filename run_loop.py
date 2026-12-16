"""Round-trip EN -> FR -> HE -> EN + judge, for texts/t*.txt x 5 noise conditions.
Usage: python3 run_loop.py --version A [--workers 4] [--only t1] [--dry-run]
Rows are appended to results/<V>.csv one at a time; a rerun skips finished rows."""
import argparse
import csv
import json
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

from claude_call import CallError, RefusalError, claude, metrics, parse_verdict
from langcheck import check as lang_check
from noise import char_noise, word_noise
from prompts import load_prompts

HERE = Path(__file__).resolve().parent
SEED = 42
CONDITIONS = [("none", 0.0), ("char", 0.2), ("char", 0.4), ("word", 0.2), ("word", 0.4)]
STEPS = [("translator-fr", "fr"), ("translator-he", "he"), ("translator-en", "en")]
FIELDS = ["text", "noise", "level", "cosine_sim", "levenshtein_sim", "judge_score",
          "meaning_preserved", "input_tokens", "output_tokens", "cost_usd", "seconds"]
LOCK = threading.Lock()


def log(path, **rec):
    rec["ts"] = datetime.now(timezone.utc).isoformat()
    with LOCK, open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush()


def total(calls, key):
    vals = [c[key] for c in calls]
    return None if any(x is None for x in vals) else round(sum(vals), 6)


def run_one(name, original, noise, level, prompts, logp):
    exp = {"text": name, "noise": noise, "level": level}
    t0 = time.monotonic()
    text = original if noise == "none" else \
        {"char": char_noise, "word": word_noise}[noise](original, level, SEED)
    log(logp, **exp, step="original", output=original)
    log(logp, **exp, step="noised", output=text)
    calls = []
    for prompt, lang in STEPS:
        r = claude("haiku", prompts[prompt], text)
        calls.append(r)
        log(logp, **exp, step=lang, model="haiku", input=text, output=r["text"],
            **{k: r[k] for k in ("input_tokens", "output_tokens", "cost_usd",
                                 "seconds", "attempts", "raw_usage")})
        if bad := lang_check(r["text"], lang):  # output already logged above
            raise CallError(f"language check failed at {lang} step: {bad}")
        text = r["text"]
    with tempfile.TemporaryDirectory() as tmp:
        m = metrics(original, text, tmp)
    log(logp, **exp, step="metrics", **m)
    # Judge sees ONLY the original, the final English, and the metrics.
    judge_in = (f"ORIGINAL:\n{original}\n\nFINAL:\n{text}\n\n"
                f"judge_tools.py metrics (already computed for these two texts):\n"
                f"{json.dumps(m)}")
    r = claude("sonnet", prompts["judge"], judge_in)
    calls.append(r)
    verdict = parse_verdict(r["text"])
    log(logp, **exp, step="judge", model="sonnet", input=judge_in, output=r["text"],
        verdict=verdict, **{k: r[k] for k in ("input_tokens", "output_tokens",
                                             "cost_usd", "seconds", "attempts")})
    if verdict["score_mismatch"]:  # logged + printed, then the computed count is stored
        msg = f"judge reported {verdict['reported_score']}, true fields = {verdict['score']}"
        log(logp, **exp, step="score_mismatch", warning=msg,
            reported_score=verdict["reported_score"], computed_score=verdict["score"])
        print(f"warning: {name}/{noise}/{level}: score mismatch: {msg}; using {verdict['score']}")
    return {**exp, **m, "judge_score": verdict["score"],
            "meaning_preserved": verdict["meaning_preserved"],
            "input_tokens": total(calls, "input_tokens"),
            "output_tokens": total(calls, "output_tokens"),
            "cost_usd": total(calls, "cost_usd"),
            "seconds": round(time.monotonic() - t0, 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True, choices=["A", "B"])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--only", help="run only this text stem, e.g. t1")
    ap.add_argument("--cond", action="append", help="limit to NOISE:LEVEL, e.g. char:0.2 (repeatable)")
    ap.add_argument("--exp", action="append", help="exact TEXT:NOISE:LEVEL, e.g. t1:char:0.2")
    ap.add_argument("--dry-run", action="store_true", help="list the grid; no calls")
    a = ap.parse_args()
    exps = {(t, n, float(lv)) for t, n, lv in (e.split(":") for e in a.exp or [])}
    prompts = load_prompts(a.version)
    for d in ("runs", "results"):
        (HERE / d).mkdir(exist_ok=True)
    logp, csvp = HERE / f"runs/log-{a.version}.jsonl", HERE / f"results/{a.version}.csv"

    done = set()
    if csvp.exists():
        with open(csvp, encoding="utf-8") as f:
            done = {(r["text"], r["noise"], float(r["level"])) for r in csv.DictReader(f)}
    texts = sorted((HERE / "texts").glob("t*.txt"))
    grid = [(p.stem, p.read_text(encoding="utf-8").strip(), n, lv)
            for p in texts if not a.only or p.stem == a.only
            for n, lv in CONDITIONS if (p.stem, n, lv) not in done
            and (not a.cond or f"{n}:{lv}" in {c.split(":")[0] + ":" + str(float(c.split(":")[1]))
                                                for c in a.cond})
            and (not exps or (p.stem, n, lv) in exps)]
    print(f"{len(done)} done, {len(grid)} to run, {a.workers} parallel")
    if a.dry_run or not grid:
        for g in grid:
            print("  ", g[0], g[2], g[3])
        return 0

    new, failed = not csvp.exists(), 0
    with open(csvp, "a", newline="", encoding="utf-8") as f, \
            ThreadPoolExecutor(max_workers=a.workers) as pool:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        futs = {pool.submit(run_one, *g, prompts, logp): g for g in grid}
        try:
            for fut in as_completed(futs):
                g = futs[fut]
                try:
                    row = fut.result()
                except (CallError, OSError, ValueError) as e:
                    failed += 1
                    status = "REFUSED" if isinstance(e, RefusalError) else "FAILED"
                    log(logp, text=g[0], noise=g[2], level=g[3], step=status, error=str(e))
                    print(f"{status} {g[0]} {g[2]} {g[3]}: {e}")
                    continue
                with LOCK:
                    w.writerow(row)
                    f.flush()
                print(f"ok {g[0]} {g[2]} {g[3]}: score={row['judge_score']} "
                      f"cos={row['cosine_sim']} ${row['cost_usd']}")
        except KeyboardInterrupt:
            print("interrupted: completed rows are saved; rerun to resume")
            pool.shutdown(wait=False, cancel_futures=True)
            return 130
    print(f"finished: {len(grid) - failed} ok, {failed} failed/refused (not written to CSV)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
