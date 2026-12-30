#!/usr/bin/env python3
"""Compute WER/CER from a CSV with reference and hypothesis columns.

Usage:
  python3 scripts/evaluate.py results/predictions.csv

Required columns: reference, hypothesis
Optional columns: speaker, l1, model
"""
import csv
import re
import sys
from collections import defaultdict


def normalize(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9' ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def edit_distance(a, b):
    dp = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, dp[0] = dp[0], i
        for j, y in enumerate(b, 1):
            cur = dp[j]
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + (x != y))
            prev = cur
    return dp[-1]


def main(path):
    totals = defaultdict(lambda: [0, 0, 0, 0])  # word_err, word_ref, char_err, char_ref
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            ref = normalize(row["reference"])
            hyp = normalize(row["hypothesis"])
            keys = ["ALL"]
            if row.get("l1"):
                keys.append(f"L1={row['l1']}")
            if row.get("model"):
                keys.append(f"model={row['model']}")
            if row.get("l1") and row.get("model"):
                keys.append(f"L1={row['l1']} model={row['model']}")
            if row.get("speaker"):
                keys.append(f"speaker={row['speaker']}")
            we = edit_distance(ref.split(), hyp.split())
            ce = edit_distance(list(ref.replace(" ", "")), list(hyp.replace(" ", "")))
            for key in keys:
                t = totals[key]
                t[0] += we
                t[1] += len(ref.split())
                t[2] += ce
                t[3] += len(ref.replace(" ", ""))
    for key in sorted(totals):
        we, wr, ce, cr = totals[key]
        print(f"{key:35s} WER={we / max(wr,1):.4f} CER={ce / max(cr,1):.4f} words={wr}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
