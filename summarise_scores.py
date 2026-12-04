"""Recompute the report's Table 1 from evaluation/scores.tsv.

Usage: python summarise_scores.py
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = {"A": "A: zero-shot", "B": "B: structured", "D": "D: B + boundary", "C": "C: D + examples"}


def mean(xs):
    return sum(xs) / len(xs)


with open(os.path.join(HERE, "evaluation", "scores.tsv"), encoding="utf-8") as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

print(f"{'Prompt':<18}{'Coverage':>10}{'Tests':>8}{'Unsupported':>13}{'Pairs':>10}{'Req ID':>8}{'Errors':>8}")
for key, name in NAMES.items():
    runs = [r for r in rows if r["run"].startswith(key)]
    cov = sorted({r["covered"] for r in runs})
    tests = mean([int(r["cases"]) for r in runs])
    uns = mean([int(r["unsupported"]) / int(r["cases"]) * 100 for r in runs])
    pairs = ", ".join(r["R2_pairs_of_3"] for r in runs)
    req = sum(r["req_id_column"] == "yes" for r in runs)
    errs = sum(int(r["errors"]) for r in runs)
    print(f"{name:<18}{'/'.join(cov) + '/11':>10}{tests:>8.1f}{uns:>12.1f}%{pairs:>10}{f'{req}/3':>8}{errs:>8}")
