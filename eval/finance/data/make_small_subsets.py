#!/usr/bin/env python3
"""Sample fixed-seed train/val subsets for small-scale experiments."""
import json
import random

random.seed(42)

DATA_DIR = "eval/finance/data"

tasks = {
    "formula": {
        "train": (f"{DATA_DIR}/formula_train_subset_500.jsonl", 100, "formula_train_small_100.jsonl"),
        "val": (f"{DATA_DIR}/formula_val_subset_300.jsonl", 50, "formula_val_small_50.jsonl"),
    },
}


def sample_jsonl(src, n, dst):
    with open(src, "r", encoding="utf-8") as f:
        lines = [line for line in f if line.strip()]
    if n > len(lines):
        raise ValueError(f"{src} has only {len(lines)} samples, requested {n}")
    sampled = random.sample(lines, n)
    with open(dst, "w", encoding="utf-8") as f:
        f.writelines(sampled)
    print(f"Wrote {n}/{len(lines)} samples from {src} -> {dst}")


for task, splits in tasks.items():
    for split, (src, n, dst) in splits.items():
        sample_jsonl(src, n, f"{DATA_DIR}/{dst}")
