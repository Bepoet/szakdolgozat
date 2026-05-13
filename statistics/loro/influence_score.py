#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
from pathlib import Path
import pandas as pd

WEIGHTS = ["A", "B", "C", "D"]

if len(sys.argv) != 2:
    print("Használat:")
    print("  python loro/influence_score.py chess/chess_olympiad_2024")
    sys.exit(1)

dataset = Path(sys.argv[1])
loro_dir = dataset / "leave_one_round_out"

rows = []

for weight in WEIGHTS:
    path = loro_dir / f"loro_all_in_one_{weight}.csv"

    if not path.exists():
        raise FileNotFoundError(f"Hiányzó fájl: {path}")

    df = pd.read_csv(path)

    loro_cols = [c for c in df.columns if c.startswith("without_r")]

    for col in loro_cols:
        round_num = int(col.replace("without_r", ""))

        influence = (df[col] - df["full"]).abs().mean()
        max_change = (df[col] - df["full"]).abs().max()
        median_change = (df[col] - df["full"]).abs().median()

        rows.append({
            "dataset": dataset.name,
            "weight": weight,
            "round": round_num,
            "influence_mean": influence,
            "influence_median": median_change,
            "influence_max": max_change,
        })

result = pd.DataFrame(rows)

agg = (
    result.groupby(["dataset", "round"])
    .agg(
        influence_mean_agg=("influence_mean", "mean"),
        influence_median_agg=("influence_median", "mean"),
        influence_max_agg=("influence_max", "mean"),
        influence_std_across_weights=("influence_mean", "std"),
    )
    .reset_index()
)

out_detail = loro_dir / "round_influence_by_weight.csv"
out_agg = loro_dir / "round_influence_aggregated.csv"

result.to_csv(out_detail, index=False)
agg.to_csv(out_agg, index=False)

print(f"Kész: {out_detail}")
print(f"Kész: {out_agg}")

print("\nAggregált round influence:")
print(agg.sort_values("round").to_string(index=False))

print("\nLegnagyobb hatású fordulók:")
print(
    agg.sort_values("influence_mean_agg", ascending=False)
    .head(5)
    .to_string(index=False)
)