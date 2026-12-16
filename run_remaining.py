"""Finish the 20-experiment grid for versions A and B in fixed batches.

  python3 run_remaining.py plan          # freeze the missing experiments into runs/plan.json
  python3 run_remaining.py run N         # run batch N (2 workers), then report progress
  python3 run_remaining.py status        # cumulative progress and recorded cost

The plan is frozen once, so an experiment that fails or is refused is attempted
exactly once and is not picked up again by a later batch. Each batch calls
run_loop.py (same prompts, models, noise, validation, no refusal retries) and a
failure never stops the batch. Tokens/cost are summed from the log lines the
batch appended; refused calls have no usage data and are counted as unknown.
"""
import csv
import json
import subprocess
import sys
from pathlib import Path

from run_loop import CONDITIONS

HERE = Path(__file__).resolve().parent
PLAN, BATCHES = HERE / "runs/plan.json", HERE / "runs/batches.jsonl"
VERSIONS, SIZE, WORKERS = ("A", "B"), 4, 2


def done(v):
    p = HERE / f"results/{v}.csv"
    if not p.exists():
        return set()
    return {(r["text"], r["noise"], float(r["level"])) for r in csv.DictReader(open(p, encoding="utf-8"))}


def log_lines(v):
    p = HERE / f"runs/log-{v}.jsonl"
    return p.read_text(encoding="utf-8").splitlines() if p.exists() else []


def plan():
    if PLAN.exists():
        sys.exit(f"{PLAN.name} already exists; delete it to re-plan")
    texts = sorted(p.stem for p in (HERE / "texts").glob("t*.txt"))
    todo = [(v, t, n, lv) for v in VERSIONS for t in texts for n, lv in CONDITIONS
            if (t, n, lv) not in done(v)]
    batches = [todo[i:i + SIZE] for i in range(0, len(todo), SIZE)]
    PLAN.write_text(json.dumps({"batches": batches}, indent=1), encoding="utf-8")
    for v in VERSIONS:
        print(f"{v}: {len(done(v))} valid done, {sum(e[0] == v for e in todo)} missing")
    for i, b in enumerate(batches, 1):
        print(f"batch {i}: " + ", ".join(f"{v} {t} {n} {lv}" for v, t, n, lv in b))


def run(n):
    batches = json.loads(PLAN.read_text(encoding="utf-8"))["batches"]
    batch = batches[n - 1]
    before = {v: len(log_lines(v)) for v in VERSIONS}
    for v in VERSIONS:  # one run_loop call per version in this batch
        exps = [f"{t}:{nz}:{lv}" for vv, t, nz, lv in batch if vv == v]
        if exps:
            cmd = [sys.executable, str(HERE / "run_loop.py"), "--version", v,
                   "--workers", str(WORKERS)] + [x for e in exps for x in ("--exp", e)]
            subprocess.run(cmd, cwd=HERE)  # non-zero exit = some failed; keep going
    rec = {"batch": n, "ok": 0, "failed": 0, "refused": 0, "calls": 0,
           "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0, "outcomes": []}
    for v in VERSIONS:
        for line in log_lines(v)[before[v]:]:
            r = json.loads(line)
            if r.get("cost_usd") is not None:
                rec["calls"] += 1
                for k in ("input_tokens", "output_tokens", "cost_usd"):
                    rec[k] += r[k]
            if r["step"] in ("judge", "FAILED", "REFUSED"):
                kind = {"judge": "ok"}.get(r["step"], r["step"].lower())
                rec[kind] += 1
                rec["outcomes"].append([v, r["text"], r["noise"], r["level"], kind,
                                        r.get("error", "")[:160]])
    rec["cost_usd"] = round(rec["cost_usd"], 6)
    with open(BATCHES, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"\nbatch {n}/{len(batches)}: {rec['ok']} ok, {rec['failed']} failed, "
          f"{rec['refused']} refused | {rec['calls']} calls, {rec['input_tokens']} in, "
          f"{rec['output_tokens']} out, ${rec['cost_usd']:.6f}")
    status()


def status():
    batches = json.loads(PLAN.read_text(encoding="utf-8"))["batches"]
    recs = [json.loads(l) for l in open(BATCHES, encoding="utf-8")] if BATCHES.exists() else []
    tot = {k: sum(r[k] for r in recs) for k in ("ok", "failed", "refused", "calls",
                                                "input_tokens", "output_tokens", "cost_usd")}
    print(f"progress: {len(recs)}/{len(batches)} batches | "
          + " | ".join(f"{v}: {len(done(v))}/20 valid" for v in VERSIONS))
    print(f"this workflow so far: {tot['ok']} ok, {tot['failed']} failed, {tot['refused']} refused"
          f" | {tot['calls']} calls, {tot['input_tokens']} in, {tot['output_tokens']} out, "
          f"${tot['cost_usd']:.6f} (refused calls: usage not recorded)")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"plan": plan, "status": status}.get(cmd, lambda: run(int(sys.argv[2])))()
