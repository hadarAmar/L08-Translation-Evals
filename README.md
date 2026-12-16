# L08 – AI Agents Evaluation: Translation Loop

## Project Overview
This project evaluates a multi-agent round-trip translation pipeline:

**English → French → Hebrew → English**

The objective is to measure how input noise affects translation quality and compare two translator prompt strategies (Version A and Version B).

## System Architecture
- Three independent translator agents.
- Character-level and word-level noise injection.
- Levenshtein and Cosine similarity metrics.
- An independent Judge Agent.
- Automated experiment execution, validation and logging.

## Experiment Design
- Four English source texts.
- Five noise conditions: none, 20% and 40% character noise, 20% and 40% word noise.
- 20 attempted experiments per version.
- Noise applied before the French translator only, using seed 42.

## Results

| Measure | Version A | Version B |
|---|---:|---:|
| Valid results | 13/20 | 14/20 |
| Mean Judge Score | 3.00 | 3.00 |

The paired A/B analysis included 12 matching experiments. No statistically significant improvement was found for Version B.

## Human Evaluation
10 Version A outputs were evaluated independently and compared against the Judge Agent and Cosine Similarity (threshold 0.85).

See [Confusion Matrix](results/confusion.md).

## Project Structure
- `.claude/agents/` – Agent definitions
- `versions/` – Version A and B prompts
- `texts/` – Test dataset
- `noise.py` – Noise injection
- `judge_tools.py` – Evaluation metrics
- `run_loop.py` – Experiment orchestration
- `plot.py` – Noise visualization
- `confusion.py` – Confusion matrices
- `ab_test.py` – Statistical testing
- `runs/` – Experiment logs
- `results/` – Data, reports and charts
- `evals.md` – Final evaluation report

## Running the Project

Requirements: Python 3.10+, Claude Code CLI and uv.

Preview:
```bash
python3 run_loop.py --version A --dry-run
```

Run experiments (API costs may apply):
```bash
python3 run_loop.py --version A
python3 run_loop.py --version B
```

Regenerate reports:
```bash
uv run plot.py --version A
uv run confusion.py
python3 ab_test.py
```

## Limitations
Some experiments were refused or produced invalid outputs. Some required reruns before producing valid results. The A/B comparison contains 12 matched pairs, and human evaluation covers 10 Version A outputs only. Results should be interpreted cautiously.

See [evals.md](evals.md) for the complete methodology, results, cost analysis and limitations.
