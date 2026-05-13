#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from pathlib import Path
import math
import pandas as pd


INPUT_DIR = Path("chess/ranks_csv")
OUTPUT_DIR = Path("statistics/top_k/results")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

WEIGHTS = ["A", "B", "C", "D"]
MIN_GAMES = 11


def extract_year(path: Path) -> str:
    return "".join(ch for ch in path.stem if ch.isdigit())[:4]


def filter_teams(df: pd.DataFrame) -> pd.DataFrame:
    if "games" in df.columns:
        df = df[df["games"] >= MIN_GAMES].copy()
    return df


def top_set(df: pd.DataFrame, rank_col: str, k: int):
    return set(df.nsmallest(k, rank_col).index)


def compute_topk_metrics(df: pd.DataFrame, model_col: str, official_col: str):
    n = len(df)

    configs = [
        ("top5", 5, 7),
        ("top10", 10, 15),
        ("top20pct", math.ceil(0.20 * n), math.ceil(0.30 * n)),
    ]

    result = {}

    for name, k, extended_k in configs:
        official_top = top_set(df, official_col, k)
        model_top = top_set(df, model_col, k)
        official_extended = top_set(df, official_col, extended_k)

        overlap = model_top & official_top
        missed = model_top - official_top
        near_miss = missed & official_extended

        result[f"{name}_k"] = k
        result[f"{name}_extended_k"] = extended_k

        result[f"{name}_overlap"] = len(overlap)
        result[f"{name}_missed"] = len(missed)
        result[f"{name}_near_miss"] = len(near_miss)

        result[f"{name}_overlap_ratio"] = len(overlap) / k if k > 0 else None
        result[f"{name}_near_miss_ratio"] = (
            len(near_miss) / len(missed) if len(missed) > 0 else 1.0
        )

    return result


def main():
    rows = []

    for path in sorted(INPUT_DIR.glob("*_clean.csv")):
        year = extract_year(path)
        df = pd.read_csv(path)
        df = filter_teams(df)

        official_col = "rank_official"

        for weight in WEIGHTS:
            model_col = f"rank_{weight}"

            if model_col not in df.columns:
                continue

            metrics = compute_topk_metrics(df, model_col, official_col)

            rows.append({
                "year": year,
                "weight": weight,
                "n_teams": len(df),
                **metrics,
            })

    out = pd.DataFrame(rows)
    out_path = OUTPUT_DIR / "top_k_results.csv"
    out.to_csv(out_path, index=False)

    print(f"Kész: {out_path}")
    print(out)


if __name__ == "__main__":
    main()