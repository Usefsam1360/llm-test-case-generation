"""Recompute the report's Table 1 from evaluation/scores.tsv.

Usage: python summarise_scores.py
"""
import csv  # reads the tab-separated scoring sheet
import os   # builds file paths

# Folder this script lives in, so it works from any working directory.
HERE = os.path.dirname(os.path.abspath(__file__))

# Row labels for Table 1, in the order the prompts build on each other.
NAMES = {"A": "A: zero-shot", "B": "B: structured", "D": "D: B + boundary", "C": "C: D + examples"}


def mean(xs):
    """Average of a list of numbers."""
    return sum(xs) / len(xs)


# Load the scoring sheet: one row per run (A1 ... C3) with the manually scored metrics.
with open(os.path.join(HERE, "evaluation", "scores.tsv"), encoding="utf-8") as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

# Header of the printed table.
print(f"{'Prompt':<18}{'Coverage':>10}{'Tests':>8}{'Unsupported':>13}{'Pairs':>10}{'Req ID':>8}{'Errors':>8}")

for key, name in NAMES.items():
    # The three runs of this prompt, e.g. A1, A2, A3.
    runs = [r for r in rows if r["run"].startswith(key)]

    cov = sorted({r["covered"] for r in runs})            # scenarios covered (out of 11)
    tests = mean([int(r["cases"]) for r in runs])         # mean number of generated tests
    # Unsupported rate: tests asserting behaviour not in the SRS, as a % of that run's tests, then averaged.
    uns = mean([int(r["unsupported"]) / int(r["cases"]) * 100 for r in runs])
    pairs = ", ".join(r["R2_pairs_of_3"] for r in runs)   # boundary pairs per run (max 3)
    req = sum(r["req_id_column"] == "yes" for r in runs)  # runs that gave every test a requirement ID
    errs = sum(int(r["errors"]) for r in runs)            # total labelling errors over the 3 runs

    print(f"{name:<18}{'/'.join(cov) + '/11':>10}{tests:>8.1f}{uns:>12.1f}%{pairs:>10}{f'{req}/3':>8}{errs:>8}")
