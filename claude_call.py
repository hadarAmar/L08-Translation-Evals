"""One isolated `claude -p` call, with retries, timeouts and strict result checks.

Token / cost numbers are copied from the CLI's JSON output only. If a field is
missing, the value is None (written as an empty CSV cell), never a guess.
"""
import json
import shutil
import subprocess
import time
from pathlib import Path

CLAUDE = shutil.which("claude")
UV = shutil.which("uv")
HERE = Path(__file__).resolve().parent


class CallError(RuntimeError):
    """A call that did not produce a usable result. Never treated as success."""


class RefusalError(CallError):
    """The model declined (safety refusal). Deterministic, so never retried."""


REFUSAL_MARKS = ("can't help with this", "anthropic.com/legal/aup")


def _cli_error(data, returncode, stderr):
    """Short error text built from the CLI's JSON fields, not its raw output."""
    if data is None:
        return f"exit {returncode}, no JSON: {stderr.strip()[-300:]}"
    meta = {k: data.get(k) for k in ("subtype", "stop_reason", "terminal_reason",
                                     "api_error_status") if data.get(k) is not None}
    msg = " ".join(str(data.get("result") or "").split())[:300]
    return f"exit {returncode} {meta}: {msg or '(empty result)'}"


def _is_refusal(data):
    text = str((data or {}).get("result") or "").lower()
    return (data or {}).get("stop_reason") == "refusal" or any(m in text for m in REFUSAL_MARKS)


def _usage(data):
    u = data.get("usage") or {}
    parts = [u.get(k) for k in ("input_tokens", "cache_creation_input_tokens",
                                "cache_read_input_tokens")]
    # input_tokens = all prompt tokens (uncached + cache write + cache read)
    inp = None if parts[0] is None else sum(p or 0 for p in parts)
    return {"input_tokens": inp, "output_tokens": u.get("output_tokens"),
            "cost_usd": data.get("total_cost_usd"), "raw_usage": u}


def claude(model, system_prompt, text, timeout=180, retries=2, cwd=None):
    """Return dict(text, input_tokens, output_tokens, cost_usd, seconds, attempts)."""
    if not CLAUDE:
        raise CallError("claude executable not found on PATH")
    cmd = [CLAUDE, "-p", "--model", model, "--system-prompt", system_prompt,
           "--output-format", "json", "--tools", "", "--strict-mcp-config",
           "--no-session-persistence"]
    errors = []
    for attempt in range(1, retries + 2):
        t0 = time.monotonic()
        try:
            p = subprocess.run(cmd, input=text, capture_output=True, text=True,
                               timeout=timeout, cwd=cwd)
        except subprocess.TimeoutExpired:
            errors.append(f"attempt {attempt}: timeout after {timeout}s")
        else:
            secs = time.monotonic() - t0
            try:
                data = json.loads(p.stdout)
            except json.JSONDecodeError:
                data = None
            if not isinstance(data, dict):
                data = None
            if _is_refusal(data):
                errors.append(f"attempt {attempt}: {_cli_error(data, p.returncode, p.stderr)}")
                raise RefusalError("; ".join(errors))  # same input -> same refusal
            if (p.returncode != 0 or data is None or data.get("is_error")
                    or data.get("subtype") != "success"):
                errors.append(f"attempt {attempt}: {_cli_error(data, p.returncode, p.stderr)}")
            elif not isinstance(data.get("result"), str) or not data["result"].strip():
                errors.append(f"attempt {attempt}: empty result")
            else:
                return {"text": data["result"].strip(), "seconds": round(secs, 2),
                        "attempts": attempt, **_usage(data)}
        if attempt <= retries:
            time.sleep(5 * attempt)
    raise CallError("; ".join(errors))


def metrics(original, final, tmpdir, timeout=600):
    """Run judge_tools.py on two texts; return its JSON dict."""
    if not UV:
        raise CallError("uv executable not found on PATH")
    a, b = Path(tmpdir) / "original.txt", Path(tmpdir) / "final.txt"
    a.write_text(original, encoding="utf-8")
    b.write_text(final, encoding="utf-8")
    try:
        p = subprocess.run([UV, "run", str(HERE / "judge_tools.py"), str(a), str(b)],
                           capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise CallError(f"judge_tools.py timed out after {timeout}s")
    if p.returncode != 0:
        raise CallError(f"judge_tools.py exit {p.returncode}: {p.stderr[-400:].strip()}")
    try:
        m = json.loads(p.stdout)
        return {k: float(m[k]) for k in ("cosine_sim", "levenshtein_sim")}
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as e:
        raise CallError(f"judge_tools.py bad output ({e}): {p.stdout[-300:]}")


BOOLS = ("meaning_preserved", "names_ok", "numbers_ok", "negation_ok", "nothing_invented")


def parse_verdict(text):
    """Extract and validate the judge's JSON. Raises CallError if invalid."""
    start = text.find("{")
    try:
        v, _ = json.JSONDecoder().raw_decode(text[start:]) if start >= 0 else (None, 0)
    except json.JSONDecodeError as e:
        raise CallError(f"judge reply is not JSON ({e}): {text[:300]}")
    if not isinstance(v, dict) or not all(isinstance(v.get(k), bool) for k in BOOLS):
        raise CallError(f"judge JSON missing boolean fields: {text[:300]}")
    if not isinstance(v.get("score"), int) or isinstance(v.get("score"), bool):
        raise CallError(f"judge JSON has no integer score: {text[:300]}")
    # The score is ALWAYS the count of true fields; the model's number is kept
    # only for the record, never used as judge_score.
    v["reported_score"] = v["score"]
    v["score"] = sum(v[k] for k in BOOLS)
    v["score_mismatch"] = v["reported_score"] != v["score"]
    return v
