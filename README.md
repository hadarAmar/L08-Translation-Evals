# L08 – AI Agents Evaluation: Translation Loop

## Project Overview
This project evaluates a multi-agent translation system using a round-trip translation pipeline:

**English → French → Hebrew → English**

The objective is to measure how input noise affects translation quality and to compare two prompting strategies (Version A and Version B).

## Architecture

The system consists of:

- **Translator Agents:** Three independent translation agents.
- **Noise Injection:** Character-level and word-level noise.
- **Evaluation Metrics:** Levenshtein Similarity and Cosine Similarity.
- **Judge Agent:** Evaluates semantic preservation and factual consistency.
- **Experiment Runner:** Automates translation experiments, logging and result collection.

## Experiment Design

- 4 English test texts.
- 5 noise conditions:
  - No noise
  - 20% character noise
  - 40% character noise
  - 20% word noise
  - 40% word noise
- 20 attempted experiments per version.
- Two prompt strategies: Version A and Version B.

## Results

| Metric | Version A | Version B |
|---|---:|---:|
| Valid experiments | 13/20 | 14/20 |
| Mean Judge Score (valid rows) | 3.00 | 3.00 |

The paired A/B analysis included 12 matching experiments.

No statistically significant improvement was found for Version B over Version A.

## Human Evaluation

10 outputs were independently labelled by a human evaluator and compared against:
- The Judge Agent
- Cosine Similarity (threshold: 0.85)

The results are documented in the confusion matrices.

## Project Structure

- `.claude/agents/` – Agent definitions
- `versions/` – Version A and B prompts
- `texts/` – Test dataset
- `noise.py` – Noise injection
- `judge_tools.py` – Evaluation metrics
- `run_loop.py` – Experiment orchestration
- `plot.py` – Noise analysis visualization
- `confusion.py` – Confusion matrix generation
- `ab_test.py` – Paired permutation test
- `runs/` – Experiment logs
- `results/` – CSV files, reports and visualizations
- `evals.md` – Final evaluation report

## Running the Project

Install dependencies and run:

```bash
python3 run_loop.py --
