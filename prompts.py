"""Load versions/<V>/*.md prompts (judge falls back to the shared versions/judge.md)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = ("translator-fr", "translator-he", "translator-en", "judge")


def load_prompts(v):
    d, prompts = HERE / "versions" / v, {}
    for name in NAMES:
        path = d / f"{name}.md"
        if not path.exists() and name == "judge" and (HERE / "versions/judge.md").exists():
            path = HERE / "versions/judge.md"  # shared judge prompt
            print(f"note: using {path.relative_to(HERE)} (no {v}/judge.md)")
        if not path.exists():
            sys.exit(f"missing prompt: {path}")
        prompts[name] = path.read_text(encoding="utf-8").strip()
    return prompts
